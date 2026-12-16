#!/usr/bin/env python3
"""JSON bridge from the launcher to the existing setup pipeline.

The bridge is a thin CLI around ``setup_wizard.pipeline.run``. It writes one
JSON object per line to stdout and never implements its own pipeline path.
"""

import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from setup_wizard import config
from setup_wizard import pipeline


class JsonEmitter:
    """Write events as single JSON lines and flush each line immediately."""

    def __init__(self, stream):
        self._stream = stream

    def emit(self, event):
        line = json.dumps(event, ensure_ascii=False, separators=(",", ":"))
        self._stream.write(line + "\n")
        self._stream.flush()


def build_parser():
    parser = argparse.ArgumentParser(
        description="Run the COMI setup pipeline with JSON line events on stdout."
    )
    parser.add_argument("--config", required=True, help="Path to the YAML config")
    parser.add_argument("--target", required=True, help="Install target directory")
    parser.add_argument(
        "--json-events",
        action="store_true",
        required=True,
        help="Emit one JSON event per line on stdout",
    )
    parser.add_argument(
        "--abort-file",
        default=None,
        help="Stop cleanly when this sentinel file exists",
    )
    return parser


def _make_callbacks(emitter, abort_path):
    def emit_step_start(index, name, total):
        emitter.emit(
            {"type": "step_start", "index": index, "name": name, "total": total}
        )

    def emit_progress(index, fraction):
        emitter.emit(
            {"type": "progress", "index": index, "fraction": fraction}
        )

    def emit_result(index, status):
        emitter.emit({"type": "result", "index": index, "status": status})


    def emit_log(message):
        emitter.emit({"type": "log", "message": message})

    def emit_error(message, step):
        emitter.emit({"type": "error", "message": message, "step": step})

    def should_abort():
        if abort_path is None:
            return False
        return abort_path.exists()

    return {
        "step_start": emit_step_start,
        "progress": emit_progress,
        "result": emit_result,
        "log": emit_log,
        "error": emit_error,
        "should_abort": should_abort,
    }


def main(argv=None, stdout=None):
    args = build_parser().parse_args(argv)
    stream = stdout if stdout is not None else sys.stdout
    emitter = JsonEmitter(stream)

    try:
        cfg = config.load(args.config)
        cfg.setdefault("install", {})["ziel"] = os.path.abspath(args.target)
    except Exception as exc:
        emitter.emit({"type": "error", "message": str(exc), "step": "config"})
        emitter.emit({"type": "done", "status": "failed", "exit": 1})
        return 1

    abort_path = Path(args.abort_file) if args.abort_file else None
    callbacks = _make_callbacks(emitter, abort_path)

    try:
        with contextlib.redirect_stdout(sys.stderr):
            pipeline.run(cfg, callbacks=callbacks)
    except pipeline.PipelineAborted:
        emitter.emit({"type": "done", "status": "aborted", "exit": 2})
        return 2
    except pipeline.PipelineStepFailed:
        emitter.emit({"type": "done", "status": "failed", "exit": 1})
        return 1
    except Exception as exc:
        emitter.emit({"type": "error", "message": str(exc), "step": "pipeline"})
        emitter.emit({"type": "done", "status": "failed", "exit": 1})
        return 1

    emitter.emit({"type": "done", "status": "ok", "exit": 0})
    return 0


if __name__ == "__main__":
    sys.exit(main())
