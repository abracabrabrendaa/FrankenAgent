# Whisper + PyAnnote Transcription Tool

A powerful batch tool that performs (1) transcription with Whisper and (2) speaker diarization with PyAnnote on local audio files.

## Features

- **Automatic Speech Recognition (ASR)**: Transcribes audio using OpenAI's Whisper models
- **Word-level Timing**: Provides precise timing for each word
- **Speaker Diarization**: Identifies and tags different speakers in the audio using PyAnnote 3.1
- **GPU Acceleration**: Optimized for CUDA-enabled systems
- **Resource Management**: Efficiently reuses models across multiple transcriptions

## Installation

1. Install the required dependencies:
```bash
pip install -r requirements_whisperx.txt
```

2. Set your HuggingFace token (required for diarization):
```bash
export HUGGINGFACE_TOKEN="your_token_here"
# or
export HF_TOKEN="your_token_here"
```

## Usage

### Basic Usage

```python
# The tool is automatically registered when imported
from core.tools.tools.whisperx_transcribe_tool import build_whisperx_transcribe_tool

# Basic configuration
config = {
    "default_model": "medium",
    "default_diarize": True
}

# Build the tool
tool = build_whisperx_transcribe_tool(config)

# Use in workflow
result = await tool({
    "thread_id": "workflow_123",
    "inputs": {
        "file_path": "/path/to/audio.mp3",
        "model": "large-v3",
        "diarize": True
    }
})
```

### Workflow Configuration

```json
{
  "name": "transcribe_audio",
  "type": "tool",
  "tool": "whisperx_transcribe_diarize",
  "config": {
    "default_model": "medium",
    "default_diarize": true,
    "timeout": 300,
    "retry_attempts": 1
  }
}
```

## Input Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `file_path` | string | **required** | Path to audio file (mp3, wav, m4a, etc.) |
| `model` | string | "large-v3" | Whisper model size (tiny, base, small, medium, large, large-v2, large-v3) |
| `language` | string | null | Language hint (e.g., "en", "fr") |
| `diarize` | boolean | true | Enable speaker diarization |
| `min_speakers` | int | null | Minimum number of speakers |
| `max_speakers` | int | null | Maximum number of speakers |
| `save_rttm` | boolean | false | Save diarization results in RTTM format |
| `rttm_output_path` | string | null | Custom path for RTTM file (defaults to `{file_path}.rttm`) |

## Output Format

```json
{
  "outputs": {
    "ok": true,
    "model": "large-v3",
    "device": "cuda",
    "language": "en",
    "text": "Hello, this is a transcription...",
    "speakers": ["SPEAKER_00", "SPEAKER_01"],
    "segments": [
      {
        "id": 0,
        "start": 0.0,
        "end": 2.5,
        "text": "Hello, this is a transcription",
        "words": [
          {
            "word": "Hello",
            "start": 0.0,
            "end": 0.8,
            "speaker": "SPEAKER_00"
          }
        ]
      }
    ]
  }
}
```

## Performance Tips

### GPU vs CPU
- **GPU (CUDA)**: Significantly faster transcription and diarization
- **CPU**: Slower but functional for smaller files

### Model Selection
- **tiny/base**: Fastest, good for real-time applications
- **small/medium**: Balanced speed/accuracy
- **large/large-v2/large-v3**: Best accuracy, slowest

### Speaker Diarization
- **min_speakers/max_speakers**: Set these when you know the expected number of speakers
- **GPU acceleration**: Diarization benefits greatly from GPU acceleration

## Supported Audio Formats

- MP3, WAV, M4A, FLAC, OGG
- Requires ffmpeg for some formats
- Automatic format detection and conversion

## Error Handling

The tool will raise clear errors for common issues:

- Missing HuggingFace token for diarization
- Invalid audio file path
- Unsupported audio format
- Insufficient GPU memory

## Resource Management

The tool automatically manages heavy resources:

- **Whisper Models**: Cached per model/device combination
- **Diarization Pipeline**: Cached per token/device combination

This ensures efficient memory usage when processing multiple files with the same configuration.

## RTTM Output Format

When `save_rttm` is enabled, the tool saves speaker diarization results in RTTM (Rich Transcription Time Marked) format. This format is widely used in speech recognition and speaker diarization research.

### RTTM File Format
```
SPEAKER <file-id> <channel-id> <start-time> <duration> <ortho> <speaker-type> <speaker-name> <conf>
```

Example:
```
SPEAKER audio_001 1 0.0 2.5 <NA> <NA> SPEAKER_00 <NA>
SPEAKER audio_001 1 2.5 1.8 <NA> <NA> SPEAKER_01 <NA>
SPEAKER audio_001 1 4.3 2.1 <NA> <NA> SPEAKER_00 <NA>
```

### Usage in Workflows
```json
{
  "tool": "whisperx_transcribe_diarize",
  "config": {
    "default_save_rttm": true,
    "default_rttm_output_path": "diarization_results.rttm"
  }
}
```

## Examples

See `examples/whisperx_workflow_example.json` for a complete workflow configuration.

## Migration from WhisperX

This tool replaces the previous WhisperX implementation with a more direct Whisper + PyAnnote approach:

- **Simplified pipeline**: No separate alignment step required
- **Better integration**: Direct Whisper transcription with PyAnnote diarization
- **Maintained compatibility**: Same input/output interface
- **Improved performance**: More efficient resource usage

The tool maintains backward compatibility while providing improved performance and reliability.
