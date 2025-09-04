#!/usr/bin/env python3
"""
Export utilities for the Whisper transcription pipeline.
Handles SRT, DOCX, and JSON export functionality.
"""

import json
from typing import Dict, Any


def _fmt_ts_srt(t):
    """Format timestamp for SRT format."""
    ms = int(round((t - int(t)) * 1000))
    s = int(t) % 60
    m = (int(t) // 60) % 60
    h = int(t) // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def export_srt(paragraphs, path):
    """
    paragraphs: [{speaker, start, end, text}]
    Writes an .srt with "SPEAKER: text" per cue.
    """
    with open(path, "w", encoding="utf-8") as f:
        for i, p in enumerate(paragraphs, 1):
            f.write(f"{i}\n")
            f.write(f"{_fmt_ts_srt(p['start'])} --> {_fmt_ts_srt(p['end'])}\n")
            speaker = p.get("speaker", "Speaker")
            text = p.get("text", "").strip()
            f.write(f"{speaker}: {text}\n\n")


def export_docx(paragraphs, path, title="Transcript"):
    """
    pip install python-docx
    """
    try:
        from docx import Document
        from docx.shared import Pt
    except ImportError:
        raise RuntimeError("python-docx not installed. pip install python-docx")

    doc = Document()
    doc.add_heading(title, level=1)

    # small table-of-contents-like header
    speakers = []
    for p in paragraphs:
        s = p.get("speaker") or "Speaker"
        if s not in speakers:
            speakers.append(s)
    doc.add_paragraph("Speakers: " + ", ".join(speakers))

    for p in paragraphs:
        s = p.get("speaker") or "Speaker"
        start = _fmt_ts_srt(p["start"]).replace(",", ".")
        end = _fmt_ts_srt(p["end"]).replace(",", ".")
        hdr = doc.add_paragraph()
        run = hdr.add_run(f"[{start} - {end}] {s}")
        run.bold = True

        body = doc.add_paragraph(p.get("text", "").strip())
        body_format = body.paragraph_format
        body_format.space_after = Pt(6)

    doc.save(path)


def export_json(result: Dict[str, Any], path: str):
    """Export the main transcription result to JSON."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


def export_sidecar_files(result: Dict[str, Any], base_path: str):
    """
    Export SRT and DOCX sidecar files if conditions are met.
    
    Args:
        result: The transcription result dictionary
        base_path: Base path for output files (without extension)
    """
    if not (result.get("ok") and result.get("paragraphs")):
        print(f"[DEBUG] Skipping sidecar exports - conditions not met")
        return
    
    print(f"[DEBUG] Exporting sidecar files with base: {base_path}")
    
    # Export SRT subtitles
    srt_path = base_path + ".srt"
    print(f"[DEBUG] Exporting SRT to: {srt_path}")
    try:
        export_srt(result["paragraphs"], srt_path)
        print(f"[DEBUG] Successfully wrote {srt_path}")
    except Exception as e:
        print(f"[ERROR] SRT export failed: {e}")
    
    # Export DOCX transcript (if python-docx available)
    try:
        docx_path = base_path + ".docx"
        print(f"[DEBUG] Exporting DOCX to: {docx_path}")
        export_docx(result["paragraphs"], docx_path, title="Interview Transcript")
        print(f"[DEBUG] Successfully wrote {docx_path}")
    except RuntimeError as e:
        print(f"[WARN] DOCX export skipped: {e}")
        print("[INFO] Install with: pip install python-docx")
    except Exception as e:
        print(f"[ERROR] DOCX export failed: {e}")
