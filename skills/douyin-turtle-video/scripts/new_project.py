"""新建一期视频工程：复制模板到 video-demo/<slug>/，并检查/安装依赖。

用法：python new_project.py <slug>        例：python new_project.py turtle_not_eating
工程建在 ~/video-demo/<slug>/，可用环境变量 VIDEO_DEMO_ROOT 改根目录。
"""
import os, shutil, subprocess, sys

ROOT = os.environ.get("VIDEO_DEMO_ROOT") or os.path.join(os.path.expanduser("~"), "video-demo")
TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "template")


def ensure_deps():
    # Python：edge-tts / imageio-ffmpeg / numpy
    missing = []
    for mod, pkg in (("edge_tts", "edge-tts"), ("imageio_ffmpeg", "imageio-ffmpeg"), ("numpy", "numpy")):
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)
    if missing:
        print("安装 Python 依赖:", missing)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *missing], check=True)
    # Node：puppeteer-core 装在 video-demo/node_modules，各期工程共用
    if not os.path.isdir(os.path.join(ROOT, "node_modules", "puppeteer-core")):
        print("安装 puppeteer-core 到", ROOT)
        os.makedirs(ROOT, exist_ok=True)
        if not os.path.exists(os.path.join(ROOT, "package.json")):
            subprocess.run("npm init -y", cwd=ROOT, shell=True, check=True, stdout=subprocess.DEVNULL)
        subprocess.run("npm i puppeteer-core@latest", cwd=ROOT, shell=True, check=True)
    # chrome-headless-shell：精简版 Chrome，渲染比完整 Chrome 快很多（render.js 优先用它，找不到才退回完整 Chrome）
    browsers = os.path.join(ROOT, ".browsers")
    has_shell = any("chrome-headless-shell.exe" in fs for _, _, fs in os.walk(browsers)) if os.path.isdir(browsers) else False
    if not has_shell:
        print("下载 chrome-headless-shell 到", browsers)
        r = subprocess.run(f'npx -y @puppeteer/browsers install chrome-headless-shell@stable --path "{browsers}"', cwd=ROOT, shell=True)
        if r.returncode != 0:
            print("  下载失败，渲染将退回完整 Chrome（会慢 3~4 倍）")
    chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if not os.path.exists(chrome) and not has_shell:
        sys.exit(f"找不到 Chrome：{chrome}，也没有 chrome-headless-shell")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    slug = sys.argv[1]
    dst = os.path.join(ROOT, slug)
    if os.path.exists(dst):
        sys.exit(f"目录已存在：{dst}（换个名字，或确认后手动删除）")
    ensure_deps()
    shutil.copytree(os.path.abspath(TEMPLATE), dst)
    print("已创建工程:", dst)
    print("下一步：改 script.json 文案 → python build.py", dst, "tts → 改 scene.html → preview → 全量")


if __name__ == "__main__":
    main()
