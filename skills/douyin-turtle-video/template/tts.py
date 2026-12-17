"""按 script.json 逐段合成配音，测量时长，生成 timeline.json（画面与字幕按它对齐）。"""
import asyncio, json, os, subprocess, wave
import edge_tts, imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
FF = imageio_ffmpeg.get_ffmpeg_exe()
AUDIO = os.path.join(HERE, "audio")
os.makedirs(AUDIO, exist_ok=True)

script = json.load(open(os.path.join(HERE, "script.json"), encoding="utf-8"))


async def synth(text, mp3):
    await edge_tts.Communicate(text, script["voice"], rate=script["rate"]).save(mp3)


def to_wav(src, dst):
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", "44100", dst], check=True)
    with wave.open(dst) as w:
        return w.getnframes() / w.getframerate()


async def main():
    t = 0.25  # 片头留白：第一句 0.4 秒内开口（提升版规范）
    timeline = []
    for i, seg in enumerate(script["segments"]):
        mp3 = os.path.join(AUDIO, f"seg{i}.mp3")
        wav = os.path.join(AUDIO, f"seg{i}.wav")
        await synth(seg["text"], mp3)
        dur = to_wav(mp3, wav)
        # 字幕按字数比例切分时间
        lens = [len(c) for c in seg["captions"]]
        total = sum(lens)
        caps, ct = [], t
        for c, n in zip(seg["captions"], lens):
            d = dur * n / total
            caps.append({"text": c, "start": round(ct, 3), "end": round(ct + d, 3)})
            ct += d
        timeline.append({"id": seg["id"], "scene": seg.get("scene", "tank"), "title": seg["title"], "start": round(t, 3),
                         "voiceStart": round(t, 3), "dur": round(dur, 3), "captions": caps, "wav": wav})
        print(f"{seg['id']:6s} start={t:6.2f}s dur={dur:5.2f}s")
        t += dur + script["gap"]
    total = max(t + 0.9, float(script.get("target", 0)))  # 片尾留白 0.9 秒；不足目标时长则补齐（target 应设为本期目标时长 25~35）
    json.dump({"total": round(total, 3), "segments": timeline},
              open(os.path.join(HERE, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"TOTAL {total:.2f}s")


asyncio.run(main())
