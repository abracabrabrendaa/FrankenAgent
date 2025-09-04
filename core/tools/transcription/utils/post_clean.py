#!/usr/bin/env python3
"""
Post-analysis:
1) Chain contiguous same-speaker into paragraphs (gap-tolerant)
2) Role map by total speaking duration over the whole file (less talk = Interviewer)
   – Strictly global, no head-window heuristics.
   – Fallback to character count if durations are missing.
Outputs: <in>.chained.json (+ optional .srt / .docx)
"""

import json, argparse
from typing import List, Dict, Optional

# ---------- SRT / DOCX (optional) ----------
def _fmt_ts_srt(t: float) -> str:
    ms = int(round((t - int(t)) * 1000))
    s = int(t) % 60
    m = (int(t) // 60) % 60
    h = int(t) // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def export_srt(paragraphs: List[Dict], path: str):
    with open(path, "w", encoding="utf-8") as f:
        for i, p in enumerate(paragraphs, 1):
            f.write(f"{i}\n")
            f.write(f"{_fmt_ts_srt(p['start'])} --> {_fmt_ts_srt(p['end'])}\n")
            spk = p.get("speaker","Speaker"); txt = p.get("text","").strip()
            f.write(f"{spk}: {txt}\n\n")

def export_docx(paragraphs: List[Dict], path: str, title="Transcript"):
    try:
        from docx import Document
        from docx.shared import Pt
    except ImportError:
        raise RuntimeError("python-docx not installed. pip install python-docx")
    doc = Document()
    doc.add_heading(title, level=1)
    seen = []
    for p in paragraphs:
        s = p.get("speaker") or "Speaker"
        if s not in seen: seen.append(s)
    doc.add_paragraph("Speakers: " + ", ".join(seen))
    for p in paragraphs:
        s = p.get("speaker") or "Speaker"
        hdr = doc.add_paragraph()
        hdr_run = hdr.add_run(f"[{_fmt_ts_srt(p['start']).replace(',', '.')} - {_fmt_ts_srt(p['end']).replace(',', '.')}]\u00A0{s}")
        hdr_run.bold = True
        body = doc.add_paragraph(p.get("text","").strip())
        body.paragraph_format.space_after = Pt(6)
    doc.save(path)

# ---------- Core: chain same-speaker paragraphs ----------
# Function removed - no longer needed with simplified approach

def chain_same_speaker(paragraphs: List[Dict]) -> List[Dict]:
    """
    Merge strictly by speaker identity.
    If two consecutive blocks have the same speaker → join, regardless of gap.
    """
    if not paragraphs:
        return []
    merged = [dict(paragraphs[0])]
    for p in paragraphs[1:]:
        last = merged[-1]
        if p.get("speaker") == last.get("speaker"):
            last["end"] = max(last["end"], p["end"])
            last["text"] = (last["text"] + " " + p["text"]).strip()
        else:
            merged.append(dict(p))
    return merged

# ---------- Role mapping: global totals ----------
def _speaker_totals(paragraphs: List[Dict]) -> Dict[str, Dict[str, float]]:
    """
    Return totals per speaker:
      - 'dur': sum of paragraph (end-start)
      - 'chars': sum of text length
    """
    totals = {}
    for p in paragraphs:
        s = p.get("speaker") or "UNKNOWN"
        dur = max(0.0, float(p["end"]) - float(p["start"]))
        ch  = len(p.get("text",""))
        t = totals.setdefault(s, {"dur":0.0, "chars":0})
        t["dur"] += dur
        t["chars"] += ch
    return totals

def map_roles_by_less_talk(paragraphs: List[Dict], interviewer_hint: Optional[str] = None) -> Dict[str, str]:
    """
    Among the top two speakers by duration, assign the *less* talkative as Interviewer.
    Fallback to character counts if durations tie or missing.
    Others remain as-is (or you can relabel to Guest_2, etc.).
    """
    totals = _speaker_totals(paragraphs)
    # remove UNKNOWN from decision but leave it mappable
    pool = {k:v for k,v in totals.items() if k != "UNKNOWN"}
    if len(pool) == 0:
        return {"UNKNOWN": "UNKNOWN"}
    if interviewer_hint and interviewer_hint in pool:
        # lock if provided; map the most talkative other to Guest
        interviewer = interviewer_hint
        guest = sorted([(k,v["dur"]) for k,v in pool.items() if k != interviewer], key=lambda x: -x[1])[0][0] if len(pool)>1 else interviewer
    else:
        # sort by duration desc
        top = sorted(pool.items(), key=lambda kv: kv[1]["dur"], reverse=True)
        if len(top) == 1:
            interviewer, guest = None, top[0][0]
        else:
            a, b = top[0][0], top[1][0]
            # less talk among top two → Interviewer
            if totals[a]["dur"] == totals[b]["dur"]:
                less = b if totals[b]["chars"] < totals[a]["chars"] else a
                more = a if less == b else b
            else:
                less = b  # because b has <= duration than a in sorted order
                more = a
            interviewer, guest = (less, more)

    mapping = {}
    if interviewer:
        mapping[interviewer] = "Interviewer"
    mapping[guest] = "Guest"
    # keep others unchanged (or add Guest_n if desired)
    for s in totals.keys():
        mapping.setdefault(s, s)
    mapping.setdefault("UNKNOWN", "UNKNOWN")
    return mapping

# ---------- Wiring ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("in_json")
    # Gap tolerance removed - now merges strictly by speaker identity
    ap.add_argument("--default-interviewer", default=None, help="e.g., SPEAKER_00")
    ap.add_argument("--out-json", default=None)
    ap.add_argument("--srt", default=None)
    ap.add_argument("--docx", default=None)
    args = ap.parse_args()

    with open(args.in_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 1) Chain same-speaker paragraphs
    raw_paras = data.get("paragraphs") or []
    paras = chain_same_speaker(raw_paras)

    # 2) Global role mapping by total duration
    role_map = map_roles_by_less_talk(paras, interviewer_hint=args.default_interviewer)

    # 3) Apply mapping (don't alter time/text)
    cleaned = []
    for p in paras:
        sp = p.get("speaker") or "UNKNOWN"
        cleaned.append({**p, "speaker": role_map.get(sp, sp)})

    # Emit
    data["paragraphs_chained"] = paras
    data["paragraphs_clean"] = cleaned
    data["role_mapping"] = role_map

    out_json = args.out_json or args.in_json.replace(".json", ".chained.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Wrote {out_json}")

    if args.srt:
        export_srt(cleaned, args.srt); print(f"Wrote {args.srt}")
    if args.docx:
        try:
            export_docx(cleaned, args.docx, title="Transcript (Chained + Global Roles)")
            print(f"Wrote {args.docx}")
        except RuntimeError as e:
            print(f"[WARN] DOCX export skipped: {e}")

if __name__ == "__main__":
    main()
