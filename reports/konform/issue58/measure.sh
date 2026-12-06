#!/usr/bin/env bash
# Issue #58: zaehlt die sichtbaren Backend-Cursor-Blitze in einem Lauf.
# Aufruf: measure.sh <run-dir> [run.log]
# Plain grep, kein rtk-grep.
set -u
RUN=${1:?run-dir fehlt}
LOG=${2:-$RUN/run.log}
if [ ! -f "$LOG" ]; then
  echo "fehlt: $LOG" >&2
  exit 1
fi
SYS=$(grep -ac 'CURSORBLIT .* w=80 h=56' "$LOG")
BLANK=$(grep -ac 'CURSORBLIT .* w=1 h=1' "$LOG")
ALL=$(grep -ac 'CURSORBLIT' "$LOG")
HDLOG=${3:-$RUN/hd_state.log}
if [ -f "$HDLOG" ]; then
  SET=$(grep -ac 'CURSOR_SET img=105' "$HDLOG" 2>/dev/null || true)
  HD=$(grep -ac 'CURSOR_HD obj=105' "$HDLOG" 2>/dev/null || true)
  HDRECT=$(grep -a 'CURSOR_HD obj=105' "$HDLOG" | tail -1)
  TRACE=$(grep -a 'CURSORTRACE\|CURSOR_TRACE' "$LOG" | tail -1)
else
  SET=-; HD=-; HDRECT=-; TRACE=-
fi
printf 'run=%s\n' "$RUN"
printf 'CURSORBLIT gesamt      = %s\n' "$ALL"
printf 'Systemblit 80x56       = %s\n' "$SYS"
printf 'Blankblit 1x1          = %s\n' "$BLANK"
printf 'CURSOR_SET img=105     = %s\n' "$SET"
printf 'CURSOR_HD obj=105      = %s\n' "$HD"
printf 'letzte Cursor-Spur     = %s\n' "$TRACE"
