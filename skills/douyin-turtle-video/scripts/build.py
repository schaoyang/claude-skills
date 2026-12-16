"""一期视频的构建入口（在工程目录里执行各步骤）。

用法：
  python build.py <工程目录> tts                  合成配音 + 生成 timeline.json
  python build.py <工程目录> preview 2 15 30       截关键帧 → preview_*.jpg，并拼成 sheet.jpg 方便一次查看
  python build.py <工程目录> render               全量渲染 → video.mp4（无音频）
  python build.py <工程目录> audio                混音 → mix.wav
  python build.py <工程目录> mux [输出名.mp4]      合成最终 mp4（yuv420p，抖音兼容）
  python build.py <工程目录> all [输出名.mp4]      tts → render → audio → mux 一条龙
"""
import os, subprocess, sys
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()


def run(cmd, cwd):
    print(">", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def tts(d): run([sys.executable, "tts.py"], d)


def preview(d, times):
    run(["node", "render.js", "preview", *times], d)
    files = [f"preview_{float(t):g}.jpg" if os.path.exists(os.path.join(d, f"preview_{float(t):g}.jpg")) else f"preview_{t}.jpg" for t in times]
    files = [f for f in files if os.path.exists(os.path.join(d, f))]
    if len(files) > 1:
        ins = sum([["-i", f] for f in files], [])
        run([FF, "-y", "-loglevel", "error", *ins, "-filter_complex",
             f"{''.join(f'[{i}]' for i in range(len(files)))}hstack={len(files)},scale={min(2400, 360 * len(files))}:-1", "sheet.jpg"], d)
        print("拼图:", os.path.join(d, "sheet.jpg"))


def render(d): run(["node", "render.js"], d)


def audio(d): run([sys.executable, "audio.py"], d)


def mux(d, out):
    # render.js 已输出 yuv420p 的 video.mp4（无音频），这里只合入音频，视频流直接复制
    run([FF, "-y", "-loglevel", "error", "-i", "video.mp4", "-i", "mix.wav",
         "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
         "-shortest", "-movflags", "+faststart", out], d)
    print("输出:", os.path.join(d, out))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    d, step, rest = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    out = rest[0] if rest else os.path.basename(d) + "_60s.mp4"
    if step == "tts": tts(d)
    elif step == "preview": preview(d, rest or ["2", "15", "30", "45", "58"])
    elif step == "render": render(d)
    elif step == "audio": audio(d)
    elif step == "mux": mux(d, out)
    elif step == "all": tts(d); render(d); audio(d); mux(d, out)
    else: sys.exit(__doc__)


if __name__ == "__main__":
    main()
