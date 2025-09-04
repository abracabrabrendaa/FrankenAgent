#!/usr/bin/env python3
"""
Convert whisper_pipeline.py JSON output to human-readable transcripts.
"""

import json
import sys
from pathlib import Path

def format_transcript(json_file, output_file=None):
    """Convert JSON output to readable transcript."""
    
    # Load the JSON result
    with open(json_file, 'r', encoding='utf-8') as f:
        result = json.load(f)
    
    if not result.get('ok', False):
        print(f"❌ Pipeline failed: {result.get('error', 'Unknown error')}")
        return
    
    # Extract basic info
    language = result.get('language', 'unknown')
    speakers = result.get('speakers', [])
    segments = result.get('segments', [])
    
    print(f"📝 Transcript Summary:")
    print(f"   Language: {language}")
    print(f"   Speakers: {len(speakers)} ({', '.join(speakers)})")
    print(f"   Segments: {len(segments)}")
    print(f"   Total text: {len(result.get('text', ''))} characters")
    print()
    
    # Format transcript
    transcript_lines = []
    transcript_lines.append(f"TRANSCRIPT ({language.upper()})")
    transcript_lines.append("=" * 50)
    transcript_lines.append(f"Speakers: {', '.join(speakers)}")
    transcript_lines.append("")
    
    for i, segment in enumerate(segments):
        start_time = format_time(segment.get('start', 0))
        end_time = format_time(segment.get('end', 0))
        speaker = segment.get('words', [{}])[0].get('speaker', 'UNKNOWN') if segment.get('words') else 'UNKNOWN'
        text = segment.get('text', '').strip()
        
        # Format: [00:00:00 - 00:00:05] SPEAKER_00: Hello, how are you?
        transcript_lines.append(f"[{start_time} - {end_time}] {speaker}: {text}")
        transcript_lines.append("")
    
    # Add full text at the end
    transcript_lines.append("FULL TEXT")
    transcript_lines.append("=" * 50)
    transcript_lines.append(result.get('text', ''))
    
    # Output
    transcript_text = '\n'.join(transcript_lines)
    
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(transcript_text)
        print(f"✅ Transcript saved to: {output_file}")
    else:
        print(transcript_text)

def format_time(seconds):
    """Convert seconds to HH:MM:SS format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"

def create_srt_subtitles(json_file, output_file):
    """Create SRT subtitle file from JSON output."""
    
    with open(json_file, 'r', encoding='utf-8') as f:
        result = json.load(f)
    
    if not result.get('ok', False):
        print(f"❌ Pipeline failed: {result.get('error', 'Unknown error')}")
        return
    
    segments = result.get('segments', [])
    
    srt_lines = []
    for i, segment in enumerate(segments, 1):
        start_time = format_srt_time(segment.get('start', 0))
        end_time = format_srt_time(segment.get('end', 0))
        speaker = segment.get('words', [{}])[0].get('speaker', 'UNKNOWN') if segment.get('words') else 'UNKNOWN'
        text = segment.get('text', '').strip()
        
        srt_lines.append(str(i))
        srt_lines.append(f"{start_time} --> {end_time}")
        srt_lines.append(f"{speaker}: {text}")
        srt_lines.append("")
    
    srt_text = '\n'.join(srt_lines)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(srt_text)
    
    print(f"✅ SRT subtitles saved to: {output_file}")

def format_srt_time(seconds):
    """Convert seconds to SRT time format (HH:MM:SS,mmm)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millisecs = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millisecs:03d}"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python format_transcript.py <json_file> [output_file]")
        print("Examples:")
        print("  python format_transcript.py test_5min_result.json")
        print("  python format_transcript.py test_5min_result.json transcript.txt")
        print("  python format_transcript.py test_5min_result.json --srt subtitles.srt")
        sys.exit(1)
    
    json_file = sys.argv[1]
    
    if not Path(json_file).exists():
        print(f"❌ File not found: {json_file}")
        sys.exit(1)
    
    if len(sys.argv) == 2:
        # Just display the transcript
        format_transcript(json_file)
    elif len(sys.argv) == 3:
        if sys.argv[2] == "--srt":
            # Create SRT subtitles
            output_file = json_file.replace('.json', '.srt')
            create_srt_subtitles(json_file, output_file)
        else:
            # Create text transcript
            output_file = sys.argv[2]
            format_transcript(json_file, output_file)
    else:
        print("❌ Invalid arguments")
        sys.exit(1)
