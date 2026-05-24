"""Command-line entrypoint for Cass-V for Codex."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .agent import analyze_task, render_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cass-v-codex",
        description="Audit a coding prompt for scope, drift, ambiguity, and next safe step.",
    )
    parser.add_argument("prompt", nargs="*", help="Task text to audit.")
    parser.add_argument(
        "-f",
        "--file",
        type=Path,
        help="Read task text from a file instead of positional arguments.",
    )
    args = parser.parse_args(argv)

    try:
        text = _read_input(args.file, args.prompt)
    except OSError as exc:
        print(f"cass-v-codex: {exc}", file=sys.stderr)
        return 2

    print(render_report(analyze_task(text)))
    return 0


def _read_input(path: Path | None, prompt_parts: list[str]) -> str:
    if path is not None:
        return path.read_text(encoding="utf-8")
    if prompt_parts:
        return " ".join(prompt_parts)
    if not sys.stdin.isatty():
        return sys.stdin.read()
    return ""
