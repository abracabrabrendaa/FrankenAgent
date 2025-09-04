# file: obs_watch.py
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pathlib import Path
import time, json
from whisper_transcribe_tool import build_whisper_transcribe_tool

WATCH = Path(r"C:\OBS\recs")
EXTS = (".mkv", ".mp4", ".wav", ".m4a")

def write_srt(out, srt_path: Path):
    def fmt(t):  # seconds -> SRT timestamp
        h=int(t//3600); m=int((t%3600)//60); s=t%60
        return f"{h:02}:{m:02}:{int(s):02},{int((s-int(s))*1000):03}"
    lines=[]; idx=1
    for seg in out["segments"]:
        start, end = seg["start"], seg["end"]
        speaker = next((w["speaker"] for w in seg["words"] if w.get("speaker")), None)
        label = f"[{speaker}] " if speaker else ""
        lines += [str(idx), f"{fmt(start)} --> {fmt(end)}", label + seg["text"].strip(), ""]
        idx += 1
    srt_path.write_text("\n".join(lines), encoding="utf-8")

class Handler(FileSystemEventHandler):
    def on_created(self, event):
        p = Path(str(event.src_path))
        if p.suffix.lower() in EXTS:
            # wait for OBS to finish writing
            while True:
                before = p.stat().st_size; time.sleep(1.5)
                if p.stat().st_size == before: break
            out = build_whisper_transcribe_tool({
                "file_path": str(p),
                "model": "large-v3-turbo",
                "compute_type": "int8_float16",  # good for 12GB
                "batch_size": 16,
                "diarize": True,
                "min_speakers": None, "max_speakers": None,
                "diar_device": "cpu"  # or "cuda" if you choose Setup B
            })
            write_srt(out, p.with_suffix(".srt"))
            Path(p.with_suffix(".json")).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    WATCH.mkdir(parents=True, exist_ok=True)
    obs = Observer(); obs.schedule(Handler(), str(WATCH), recursive=False)
    obs.start()
    try:
        while True: time.sleep(5)
    finally: obs.stop(); obs.join()
