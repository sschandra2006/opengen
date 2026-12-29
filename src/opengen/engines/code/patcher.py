"""Strict unified-diff (`udiff`) patch applier with mismatch rejection."""
from __future__ import annotations

import re
from typing import List


_HUNK_RE = re.compile(r"^@@\s+-(\d+)(?:,(\d+))?\s+\+(\d+)(?:,(\d+))?\s+@@")


def apply_unified_diff(original: str, diff_text: str) -> str:
    """Applies unified diff hunks strictly, raising ValueError on any context mismatch."""
    lines = original.splitlines(keepends=True)
    # Normalize missing trailing newline for line-level matching
    diff_lines = diff_text.splitlines(keepends=False)

    out: List[str] = []
    cursor = 0
    idx = 0
    hunks_applied = 0

    while idx < len(diff_lines):
        line = diff_lines[idx]
        if line.startswith(("---", "+++")) or not line.strip():
            idx += 1
            continue
        match = _HUNK_RE.match(line)
        if not match:
            idx += 1
            continue
        start_old = max(0, int(match.group(1)) - 1)
        if start_old < cursor:
            raise ValueError("Overlapping or out-of-order unified diff hunk")
        out.extend(lines[cursor:start_old])
        pos = start_old
        idx += 1
        hunks_applied += 1

        while idx < len(diff_lines) and not diff_lines[idx].startswith("@@"):
            hline = diff_lines[idx]
            if hline.startswith("\\"):
                idx += 1
                continue
            tag = hline[:1]
            content = hline[1:]
            if tag == " ":
                if pos >= len(lines) or lines[pos].rstrip("\r\n") != content:
                    raise ValueError(f"Unified diff context mismatch at line {pos + 1}")
                out.append(lines[pos])
                pos += 1
            elif tag == "-":
                if pos >= len(lines) or lines[pos].rstrip("\r\n") != content:
                    raise ValueError(f"Unified diff deletion mismatch at line {pos + 1}")
                pos += 1
            elif tag == "+":
                out.append(content + "\n")
            else:
                raise ValueError(f"Unexpected unified diff prefix: {tag!r}")
            idx += 1
        cursor = pos

    if hunks_applied == 0:
        raise ValueError("No valid unified diff hunks found")
    out.extend(lines[cursor:])
    return "".join(out)
