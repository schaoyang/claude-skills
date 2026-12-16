// 并行逐帧渲染 scene.html → video.mp4（无音频，build.py mux 再合音频）
// 用法：node render.js                      渲染全片
//       node render.js preview 3 12.5 30    只截指定秒数到 preview_*.jpg
//
// 提速要点（相对旧版：每帧截图写成 JPEG 文件 → 全部截完再用 ffmpeg 编码）：
//   1. 优先用 chrome-headless-shell（精简版 Chrome，启动快、占用少），找不到才退回完整 Chrome
//   2. 截图开 optimizeForSpeed
//   3. 不落盘：每个 worker 把截图通过管道直接喂给自己的 ffmpeg，边截边编码成一段 mp4
//   4. 各段编码时直接转成标准 yuv420p，最后用 concat 无损拼接
//   5. worker 数按 CPU 核数自动定（每个 worker = 1 个浏览器 + 1 个 ffmpeg）
const puppeteer = require("puppeteer-core");
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn, execFileSync } = require("child_process");

const FPS = 30, W = 1080, H = 1920;
const WORKERS = Number(process.env.WORKERS) || Math.max(2, Math.min(8, Math.floor(os.cpus().length / 2)));
const timeline = JSON.parse(fs.readFileSync(path.join(__dirname, "timeline.json"), "utf8"));
const url = "file:///" + path.join(__dirname, "scene.html").replace(/\\/g, "/");

// ---------- 找浏览器 / ffmpeg ----------
function findFile(dir, name, depth = 6) {
  if (!fs.existsSync(dir) || depth < 0) return null;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isFile() && e.name.toLowerCase() === name) return p;
    if (e.isDirectory()) { const r = findFile(p, name, depth - 1); if (r) return r; }
  }
  return null;
}
function resolveBrowser() {
  const shell = process.env.CHROME_SHELL
    || findFile(path.join(__dirname, "..", ".browsers"), "chrome-headless-shell.exe");
  if (shell && fs.existsSync(shell)) return { executablePath: shell, headless: "shell", kind: "headless-shell" };
  return { executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, kind: "chrome" };
}
const FF = process.env.FFMPEG || execFileSync("python", ["-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"]).toString().trim();

const BROWSER = resolveBrowser();
const launch = () => puppeteer.launch({
  executablePath: BROWSER.executablePath,
  headless: BROWSER.headless,
  protocolTimeout: 120000,
  timeout: 120000,
  args: ["--allow-file-access-from-files", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--hide-scrollbars"],
});

async function openPage(browser) {
  // 直接用浏览器启动时自带的空白页：headless-shell 下 newPage() 首次要约 9 秒，之后每次约 3 秒
  const page = (await browser.pages())[0] || (await browser.newPage());
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.evaluateOnNewDocument((tl) => { window.TIMELINE = tl; }, timeline);
  await page.goto(url, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  return page;
}
const shot = (page) => page.screenshot({ type: "jpeg", quality: 92, optimizeForSpeed: true, captureBeyondViewport: false });

// ---------- 预览 ----------
async function preview(times) {
  const browser = await launch();
  const page = await openPage(browser);
  for (const t of times) {
    await page.evaluate((t) => window.render(t), t);
    fs.writeFileSync(path.join(__dirname, `preview_${t}.jpg`), await shot(page));
  }
  await browser.close();
  console.log("preview done");
}

// ---------- 全量：每个 worker 渲染连续一段帧，边截边编码 ----------
function startEncoder(out) {
  const ff = spawn(FF, [
    "-y", "-loglevel", "error",
    "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-",
    "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-threads", "2",
    "-movflags", "+faststart", out,
  ], { stdio: ["pipe", "inherit", "inherit"] });
  const done = new Promise((res, rej) => ff.on("close", (c) => (c === 0 ? res() : rej(new Error(`ffmpeg exit ${c}`)))));
  const write = (buf) => new Promise((res) => (ff.stdin.write(buf) ? res() : ff.stdin.once("drain", res)));
  return { write, end: () => { ff.stdin.end(); return done; } };
}

async function renderAll() {
  const total = Math.round(timeline.total * FPS);
  const tmp = path.join(__dirname, ".segments");
  fs.rmSync(tmp, { recursive: true, force: true });
  fs.mkdirSync(tmp);
  console.log(`browser=${BROWSER.kind} workers=${WORKERS} frames=${total}`);
  const t0 = Date.now();
  let done = 0;
  const segs = [];
  // 每个 worker 一个独立浏览器 + 它自带的标签页：
  //   - 实测共用一个浏览器开多标签时各页抢同一个渲染进程，渲染慢 2 倍多；
  //   - 完整 Chrome 的后台标签页还不刷新画面。
  // 浏览器并行启动。实测（16 核 Windows，60 秒视频 1800 帧）：
  //   并行启动 8 个 + 用自带标签页：准备 60s + 渲染 36s = 96s（最快，采用）
  //   依次启动 8 个：127s；共用 1 个浏览器开 8 个标签：126s（渲染慢 2 倍多）
  // 准备阶段慢在 puppeteer 首次拿到页面（browser.pages()）固定约 8 秒，与代理、版本无关，暂无解。
  const workers = await Promise.all(Array.from({ length: WORKERS }, async () => {
    const browser = await launch();
    return { browser, page: await openPage(browser) };
  }));
  console.log(`browser ready in ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  await Promise.all(workers.map(async ({ browser, page }, w) => {
    const from = Math.floor((total * w) / WORKERS), to = Math.floor((total * (w + 1)) / WORKERS);
    const out = path.join(tmp, `seg${w}.mp4`);
    segs[w] = out;
    const enc = startEncoder(out);
    for (let i = from; i < to; i++) {
      await page.evaluate((t) => window.render(t), i / FPS);
      await enc.write(await shot(page));
      if (++done % 300 === 0) console.log(`${done}/${total} frames, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
    }
    await page.close();
    await enc.end();
  }));
  await Promise.all([...new Set(workers.map((x) => x.browser))].map((b) => b.close()));
  // 无损拼接各段
  const list = path.join(tmp, "list.txt");
  fs.writeFileSync(list, segs.map((s) => `file '${s.replace(/\\/g, "/")}'`).join("\n"));
  execFileSync(FF, ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list, "-c", "copy", "-movflags", "+faststart", path.join(__dirname, "video.mp4")]);
  fs.rmSync(tmp, { recursive: true, force: true });
  console.log(`done ${total} frames in ${((Date.now() - t0) / 1000).toFixed(0)}s → video.mp4`);
}

(async () => {
  if (process.argv[2] === "preview") await preview(process.argv.slice(3).map(Number));
  else await renderAll();
})().catch((e) => { console.error(e); process.exit(1); });
