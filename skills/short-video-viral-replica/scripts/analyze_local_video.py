# -*- coding: utf-8 -*-
"""本地短视频爆款分析 - 一体化预处理脚本（可移植版）

探测视频信息 + 抽关键帧 + 导出音频 + faster-whisper 离线转写口播。
ffmpeg 自动探测（优先 imageio-ffmpeg，其次系统 PATH）；路径全部参数化，无硬编码。

用法:
    python analyze_local_video.py <视频文件或目录> [--out 输出目录] [--interval 5] [--model small] [--lang zh]

依赖: imageio-ffmpeg (提供 ffmpeg), faster-whisper
"""
import os
import sys
import glob
import argparse
import subprocess
import shutil


def find_ffmpeg():
    """优先 imageio-ffmpeg 自带的 ffmpeg，其次系统 PATH 上的 ffmpeg。"""
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.isfile(exe):
            return exe
    except Exception:
        pass
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    return None


def ensure_ffmpeg():
    ff = find_ffmpeg()
    if not ff:
        sys.exit(
            "✗ 未找到 ffmpeg。请先安装依赖：\n"
            "  1) 运行本 skill 的 setup_env 建好隔离 venv（会自动装 imageio-ffmpeg）；或\n"
            "  2) 在系统安装 ffmpeg 并确保其在 PATH。\n"
            "技能目录：<skill>/setup_env.(sh|ps1)"
        )
    # faster-whisper 解码音频需要 ffmpeg 在 PATH
    os.environ["PATH"] = os.path.dirname(ff) + os.pathsep + os.environ.get("PATH", "")
    return ff


def get_video_files(path):
    if os.path.isdir(path):
        return sorted(glob.glob(os.path.join(path, "**", "*.mp4"), recursive=True))
    return [path]


def probe(ff, path):
    out = subprocess.run([ff, "-i", path], capture_output=True, text=True,
                         encoding="utf-8", errors="ignore").stderr
    import re
    dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+)\.(\d+)", out)
    sec = None
    if dur:
        h, m, s, ms = map(int, dur.groups())
        sec = h * 3600 + m * 60 + s + ms / 100.0
    vid = re.search(r"Video:\s*(\w+).*?,\s*(\d+)x(\d+)", out)
    res = f"{vid.group(2)}x{vid.group(3)}" if vid else "?"
    vcodec = vid.group(1) if vid else "?"
    return sec, res, vcodec, "Y" if "Audio:" in out else "N", "Y" if "Subtitle:" in out else "N"


def detect_shots(ff, src, threshold=0.25):
    """场景切点检测：返回切点秒数列表（首帧不算）。短平快素材必备。"""
    import re
    p = subprocess.run(
        [ff, "-v", "info", "-i", src,
         "-vf", f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="ignore")
    return [float(x) for x in re.findall(r"pts_time:([0-9.]+)", p.stderr or "")]


def extract_frames_and_audio(ff, src, frame_dir, audio_dir, interval=5.0):
    """抽帧 + 导出音频。

    音频同时导出：<stem>.m4a（留档）与 <stem>.wav（16k 单声道，供 ASR 用 numpy 直读）。
    后者是为了绕开 faster-whisper 用 PyAV 解 m4a 时在 av>=19 抛
    TypeError: open() got an unexpected keyword argument 'metadata_errors' 的问题。
    """
    os.makedirs(frame_dir, exist_ok=True)
    os.makedirs(audio_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(src))[0]
    rate = 1.0 / float(interval) if interval and interval > 0 else 1.0
    subprocess.run([ff, "-y", "-i", src, "-vf", f"fps={rate:.8g},scale=720:-1",
                    "-q:v", "3", os.path.join(frame_dir, "frame_%04d.jpg")],
                   capture_output=True, encoding="utf-8", errors="ignore")
    m4a_out = os.path.join(audio_dir, stem + ".m4a")
    wav_out = os.path.join(audio_dir, stem + ".wav")
    subprocess.run([ff, "-y", "-i", src, "-vn", "-acodec", "copy", m4a_out],
                   capture_output=True, encoding="utf-8", errors="ignore")
    subprocess.run([ff, "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
                    "-c:a", "pcm_s16le", wav_out],
                   capture_output=True, encoding="utf-8", errors="ignore")
    frames = sorted(os.listdir(frame_dir)) if os.path.isdir(frame_dir) else []
    if not os.path.exists(m4a_out):
        m4a_out = None
    if not os.path.exists(wav_out):
        wav_out = None
    return frames, m4a_out, wav_out


def load_wav_np(path):
    """读 16k 单声道 wav 成 float32 numpy 数组（faster-whisper 直接接受 ndarray）。"""
    import wave
    import numpy as np
    with wave.open(path, "rb") as w:
        if w.getnchannels() != 1 or w.getframerate() != 16000:
            return None
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _build_model(model_size):
    from faster_whisper import WhisperModel
    try:
        return WhisperModel(model_size, device="cpu", compute_type="int8",
                            local_files_only=True)
    except Exception:
        # 本地无缓存时才允许联网下载
        return WhisperModel(model_size, device="cpu", compute_type="int8")


def transcribe(audio, out_txt, lang="zh", model_size="small"):
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        sys.exit(
            "✗ 未安装 faster-whisper。请运行技能目录下的 setup_env 建好隔离 venv：\n"
            "  bash setup_env.sh   (Linux/macOS)  或  pwsh -File setup_env.ps1   (Windows)"
        )
    model = _build_model(model_size)

    # 优先用 numpy 数组（绕开 PyAV 解码 m4a 的兼容性问题）；取不到再退回文件路径
    source = None
    if audio and audio.lower().endswith(".wav"):
        try:
            source = load_wav_np(audio)
        except Exception:
            source = None
    if source is None:
        source = audio

    segs, info = model.transcribe(source, language=lang, beam_size=5,
                                  vad_filter=True)
    lines = [f"[{s.start:5.1f}-{s.end:5.1f}] {s.text}" for s in segs]
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return info.language, info.language_probability, lines


def main():
    ap = argparse.ArgumentParser(description="本地短视频预处理：抽帧+离线ASR转写口播")
    ap.add_argument("src", nargs="+", help="视频文件（可多个）或目录")
    ap.add_argument("--out", default=None, help="输出目录（默认 <src父目录>/analysis_out 或 ./analysis_out）")
    ap.add_argument("--interval", type=float, default=None,
                    help="抽帧间隔秒数，支持小数。不传时：片长≤30s 用 0.5，否则用 5")
    ap.add_argument("--scene", action="store_true", default=True,
                    help="同时做场景切点检测并写 shots.txt（默认开）")
    ap.add_argument("--no-scene", dest="scene", action="store_false",
                    help="关闭场景切点检测")
    ap.add_argument("--threshold", type=float, default=0.25, help="切点检测阈值（默认 0.25）")
    ap.add_argument("--model", default="small", help="faster-whisper 模型（默认 small）")
    ap.add_argument("--lang", default="zh", help="ASR 语言（默认 zh）")
    A = ap.parse_args()

    ff = ensure_ffmpeg()
    if A.out is None:
        first = A.src[0]
        base = first if os.path.isdir(first) else os.path.dirname(os.path.abspath(first))
        A.out = os.path.join(base, "analysis_out")

    files = []
    for s in A.src:
        files.extend(get_video_files(s))
    seen, uniq = set(), []
    for f in files:
        a = os.path.abspath(f)
        if a not in seen:
            seen.add(a)
            uniq.append(f)
    files = uniq
    if not files:
        sys.exit(f"✗ 在 {', '.join(A.src)} 未找到任何 mp4 文件")
    print(f"共 {len(files)} 个视频，输出到 {A.out}")
    for f in files:
        stem = os.path.splitext(os.path.basename(f))[0]
        bdir = os.path.join(A.out, stem)
        fd = os.path.join(bdir, "frames")
        ad = os.path.join(bdir, "audio")
        sec, res, vc, ha, hs = probe(ff, f)
        dur_s = f"{sec:.1f}s" if sec else "?"
        print(f"\n=== {os.path.basename(f)} | {dur_s} | {res} | {vc} | 音频{ha} 字幕轨{hs}")
        interval = A.interval if A.interval else (0.5 if (sec and sec <= 30) else 5)
        frames, m4a, wav = extract_frames_and_audio(ff, f, fd, ad, interval)
        print(f"  抽帧间隔:{interval}s 帧数:{len(frames)} 音频:{os.path.basename(m4a) if m4a else '无'}")
        if A.scene:
            cuts = detect_shots(ff, f, A.threshold)
            with open(os.path.join(bdir, "shots.txt"), "w", encoding="utf-8") as sf:
                sf.write(f"# 场景切点（阈值 {A.threshold}，不含首帧）\n")
                sf.write("\n".join(f"{c:.2f}" for c in cuts) + "\n")
            gap = (f"，平均 {sec / (len(cuts) + 1):.2f}s/镜" if (sec and cuts) else "")
            print(f"  切点:{len(cuts)} 个{gap}")
        if wav and ha == "Y":
            lang, prob, lines = transcribe(wav, os.path.join(bdir, "transcript.txt"),
                                            lang=A.lang, model_size=A.model)
            print(f"  ASR:{lang}({prob:.2f}) 行数:{len(lines)}")
        elif m4a and ha == "Y":
            lang, prob, lines = transcribe(m4a, os.path.join(bdir, "transcript.txt"),
                                            lang=A.lang, model_size=A.model)
            print(f"  ASR:{lang}({prob:.2f}) 行数:{len(lines)}")
        print(f"  输出: {bdir}")


if __name__ == "__main__":
    main()
