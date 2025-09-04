#!/usr/bin/env python3
"""
Alignment utilities for the Whisper transcription pipeline.
Handles word-to-speaker alignment, speaker timeline building, and smoothing logic.
"""

from typing import Dict, Any, List


def build_speaker_timeline(diarization) -> List[Dict[str, Any]]:
    """
    Robustly extract (start,end,speaker) from different PyAnnote versions.
    """
    tl = []
    try:
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            tl.append({"start": float(turn.start), "end": float(turn.end), "speaker": str(speaker)})
        return tl
    except Exception:
        pass

    if hasattr(diarization, "get_timeline"):
        for seg in diarization.get_timeline():
            tl.append({"start": float(seg.start), "end": float(seg.end), "speaker": str(getattr(seg, "label", "UNKNOWN"))})
        return tl

    if hasattr(diarization, "segments"):
        for seg in diarization.segments:
            tl.append({"start": float(seg.start), "end": float(seg.end), "speaker": str(getattr(seg, "label", "UNKNOWN"))})
        return tl

    if hasattr(diarization, "annotation"):
        for seg in diarization.annotation:
            tl.append({"start": float(seg.start), "end": float(seg.end), "speaker": str(getattr(seg, "label", "UNKNOWN"))})
        return tl

    return tl


def find_speaker(ts: float, tl: List[Dict[str, Any]]) -> str:
    """Find the speaker for a given timestamp."""
    for seg in tl:
        if seg["start"] <= ts <= seg["end"]:
            return seg["speaker"]
    # closest within 0.5s
    closest, dmin = None, 1e9
    for seg in tl:
        d = seg["start"] - ts if ts < seg["start"] else ts - seg["end"] if ts > seg["end"] else 0.0
        if d < dmin:
            dmin, closest = d, seg
    return closest["speaker"] if closest and dmin <= 0.5 else "UNKNOWN"


def align_words_with_speakers(merged_words: List[Dict[str, Any]], diarization, cfg) -> Dict[str, Any]:
    """Align words with speaker diarization results."""
    tl = build_speaker_timeline(diarization)
    if not merged_words:
        return {"segments": [], "language": "unknown"}

    # --- smoothing params ---
    WIN = cfg.smoothing_window      # seconds, sliding window for majority vote
    MIN_TURN = cfg.min_turn_duration  # seconds, minimum duration per speaker turn
    HYST = cfg.hysteresis            # seconds, evidence needed before switching
    GAP = cfg.segment_gap            # seconds between words to break segments

    # Precompute a smoothed speaker for each word using windowed majority vote
    times = [(w["start"] + w["end"]) / 2.0 for w in merged_words]
    raw_spk = []
    
    # Clean the warm-up: ignore first 15s of diarization (often noisy)
    for t in times:
        if t < 15.0:
            raw_spk.append("INTRO")  # Generic label for warm-up period
        else:
            raw_spk.append(find_speaker(t, tl))
    
    sm_spk = []
    n = len(merged_words)
    j0 = 0
    for i, t in enumerate(times):
        # expand window [t-WIN/2, t+WIN/2]
        t0, t1 = t - WIN/2, t + WIN/2
        while j0 < n and times[j0] < t0: 
            j0 += 1
        j1 = i
        while j1 + 1 < n and times[j1 + 1] <= t1: 
            j1 += 1
        # vote
        counts = {}
        for k in range(j0, j1 + 1):
            s = raw_spk[k]
            counts[s] = counts.get(s, 0) + 1
        vote = max(counts.items(), key=lambda kv: kv[1])[0] if counts else raw_spk[i]
        sm_spk.append(vote)

    # Hysteresis & min-turn enforcement
    def enforce_hysteresis(words, labels):
        out = []
        last_spk = None
        last_change_t = words[0]["start"]
        for idx, (w, s) in enumerate(zip(words, labels)):
            tmid = (w["start"] + w["end"]) / 2.0
            cur = s if s != "UNKNOWN" else (last_spk or "UNKNOWN")
            if last_spk is None:
                last_spk = cur
            if cur != last_spk:
                # require both: enough time since last change AND evidence window says switch
                if (tmid - last_change_t) >= MIN_TURN:
                    last_spk = cur
                    last_change_t = tmid
                else:
                    cur = last_spk
            out.append(cur)
        
        # pass 2: merge tiny tail turns < MIN_TURN back to previous
        segs = []
        seg_start = 0
        for i in range(1, len(out) + 1):
            if i == len(out) or out[i] != out[i - 1]:
                t0 = words[seg_start]["start"]
                t1 = words[i - 1]["end"]
                sp = out[i - 1]
                if (t1 - t0) < MIN_TURN and segs:
                    # fold into previous
                    prev = segs[-1]
                    for k in range(seg_start, i):
                        out[k] = prev["speaker"]
                segs.append({"start": t0, "end": t1, "speaker": out[i - 1]})
                seg_start = i
        
        # UNKNOWN cleanup: back/forward fill
        for i in range(len(out)):
            if out[i] == "UNKNOWN":
                out[i] = out[i - 1] if i and out[i - 1] != "UNKNOWN" else out[i]
        for i in range(len(out) - 2, -1, -1):
            if out[i] == "UNKNOWN":
                out[i] = out[i + 1]
        return out

    spk_labels = enforce_hysteresis(merged_words, sm_spk)

    # Keep raw speaker labels - no artificial breaking of segments
    spk_labels = spk_labels

    # Build readable segments by speaker with short gap tolerance
    out_segments: List[Dict[str, Any]] = []
    cur: List[Dict[str, Any]] = []

    def flush():
        if not cur:
            return
        out_segments.append({
            "start": cur[0]["start"],
            "end": cur[-1]["end"],
            "text": " ".join(w["word"] for w in cur),
            "words": list(cur)
        })
        cur.clear()

    last_gap_end = None
    last_speaker = None
    for w, sp in zip(merged_words, spk_labels):
        ww = {"word": w["word"], "start": w["start"], "end": w["end"], "speaker": sp}
        
        # flush if (a) long gap, OR (b) speaker actually changed
        if cur and ((w["start"] - last_gap_end > GAP) or (sp != last_speaker)):
            flush()
        
        cur.append(ww)
        last_gap_end = w["end"]
        last_speaker = sp

    flush()
    return {"segments": out_segments, "language": "unknown"}
