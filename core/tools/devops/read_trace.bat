@echo off
REM Batch file to read rogue trace files easily
REM Usage: read_trace.bat [trace_file] [options]

if "%1"=="" (
    echo Usage: read_trace.bat [trace_file] [options]
    echo.
    echo Examples:
    echo   read_trace.bat rogue_trace.jsonl
    echo   read_trace.bat rogue_trace.jsonl --summary
    echo   read_trace.bat rogue_trace.jsonl --types print_call,stream_write
    echo   read_trace.bat rogue_trace.jsonl --search "workflow"
    echo.
    echo Options:
    echo   --types ^<type1,type2,...^>  Filter by event types
    echo   --search ^<text^>            Search for text in events
    echo   --summary                    Show only summary
    echo.
    pause
    exit /b 1
)

python read_rogue_trace.py %*
pause
