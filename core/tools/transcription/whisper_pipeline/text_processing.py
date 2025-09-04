#!/usr/bin/env python3
"""
Text processing utilities for the Whisper transcription pipeline.
Handles paragraphization, deduplication, and text normalization.
"""

import re
from typing import Dict, Any, List


def paragraphize(segments, gap_sec=1.0, max_chars=800):
    """
    Merge consecutive words by the same speaker into paragraphs.
    Break when:
      - speaker changes, or
      - pause between words > gap_sec, or
      - sentence-ending punctuation reached and paragraph is long enough, or
      - paragraph exceeds max_chars (failsafe).
    Returns a list of dicts: {speaker, start, end, text}
    """
    _SENT_END = re.compile(r"[\.!?…]+$")
    
    paras = []
    cur_spk, cur_start, cur_end, buf = None, None, None, []

    def flush():
        nonlocal cur_spk, cur_start, cur_end, buf
        if not buf:
            return
        text = " ".join(buf).strip()
        paras.append({"speaker": cur_spk, "start": cur_start, "end": cur_end, "text": text})
        cur_spk, cur_start, cur_end, buf = None, None, None, []

    last_end = None
    for seg in segments:
        for w in seg.get("words", []) or []:
            sp = w.get("speaker") or "UNKNOWN"
            ws, we, t = float(w.get("start") or 0.0), float(w.get("end") or 0.0), (w.get("word") or "").strip()

            # start new paragraph if speaker changes or long pause
            if cur_spk is None or sp != cur_spk or (last_end is not None and ws - last_end > gap_sec):
                flush()
                cur_spk, cur_start = sp, ws
                buf = []

            buf.append(t)
            cur_end = we
            last_end = we

            # split at sentence end if long enough or very long paragraph
            if (_SENT_END.search(t) and len(" ".join(buf)) >= 120) or len(" ".join(buf)) >= max_chars:
                flush()

    flush()
    return paras


def deduplicate_words(merged_words: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Light identity-based dedup (only drop true duplicates).
    """
    print("[DEBUG] Light deduplication of identical words...")
    deduped = []
    for w in sorted(merged_words, key=lambda x: (x["start"], x["end"])):
        if deduped and abs(w["start"] - deduped[-1]["start"]) < 0.12 and w["word"] == deduped[-1]["word"]:
            # same word in overlap → drop second copy
            print(f"[DEBUG] Dropping duplicate word '{w['word']}' at {w['start']:.2f}s")
            continue
        deduped.append(w)
    
    print(f"[DEBUG] After deduplication: {len(deduped)} words")
    return deduped


def normalize_segments(aligned: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Normalize segments to match expected schema."""
    segments_out = []
    for i, s in enumerate(aligned.get("segments", [])):
        # Expect: {start, end, text, words:[{word,start,end,speaker?}]}
        words = []
        for w in s.get("words", []) or []:
            words.append({
                "word": w.get("word"),
                "start": float(w.get("start")) if w.get("start") is not None else None,
                "end": float(w.get("end")) if w.get("end") is not None else None,
                "speaker": w.get("speaker")
            })
        segments_out.append({
            "id": i,
            "start": float(s.get("start", 0.0)),
            "end": float(s.get("end", 0.0)),
            "text": (s.get("text") or "").strip(),
            "words": words
        })
    return segments_out


def collect_speakers(aligned: Dict[str, Any]) -> List[str]:
    """Collect unique speakers from aligned segments."""
    speakers = set()
    for s in aligned.get("segments", []):
        for w in s.get("words", []) or []:
            sp = w.get("speaker")
            if sp and sp != "UNKNOWN":
                speakers.add(sp)
    return sorted(speakers)


def create_basic_segments(merged_words: List[Dict[str, Any]], language: str = "unknown") -> Dict[str, Any]:
    """Create basic segments without speaker alignment."""
    aligned = {"segments": [], "language": language}
    cur: List[Dict[str, Any]] = []
    last_gap_end = None
    for w in merged_words:
        if last_gap_end is not None and w["start"] - last_gap_end > 1.5:
            if cur:
                aligned["segments"].append({
                    "start": cur[0]["start"], "end": cur[-1]["end"],
                    "text": " ".join(x["word"] for x in cur),
                    "words": [{"word": x["word"], "start": x["start"], "end": x["end"], "speaker": None} for x in cur]
                })
                cur = []
        cur.append(w)
        last_gap_end = w["end"]
    if cur:
        aligned["segments"].append({
            "start": cur[0]["start"], "end": cur[-1]["end"],
            "text": " ".join(x["word"] for x in cur),
            "words": [{"word": x["word"], "start": x["start"], "end": x["end"], "speaker": None} for x in cur]
        })
    return aligned
