"""Advance a starting release version along its baseline's first-parent git history.

Follows the exact major.work_day.daily_commits scheme from hlsync:
  - version.json anchors a starting version (e.g. "1.0.1") and baseline commit SHA.
  - work_day advances by 1 for each distinct commit date since the baseline.
  - daily_commits counts commits on the latest commit date (offset by baseline increment on day 0).
"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

VERSION_PATTERN = re.compile(r"[1-9][0-9]*\.(?:0|[1-9][0-9]*)\.[1-9][0-9]*")


def git_version(root: Path) -> str:
    baseline = json.loads((root / "version.json").read_text())
    version, commit = baseline["version"], baseline["commit"]
    if (
        not isinstance(version, str)
        or VERSION_PATTERN.fullmatch(version) is None
        or not isinstance(commit, str)
        or re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", commit) is None
    ):
        raise ValueError(
            "version.json requires a valid starting version and a full commit ID"
        )
    major, work_day, increment = map(int, version.split("."))
    result = subprocess.run(
        ["git", "log", "--first-parent", "--format=%H %cI", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    dates = []
    for line in result.stdout.splitlines():
        sha, timestamp = line.split()
        dates.append(datetime.fromisoformat(timestamp).date())
        if sha == commit:
            break
    else:
        raise ValueError(
            "version baseline is missing from first-parent history; "
            "fetch the full history or correct version.json"
        )
    if dates != sorted(dates, reverse=True):
        raise ValueError("commit dates go backwards in the version baseline's history")
    work_day += len(set(dates)) - 1
    daily_commits = dates.count(dates[0])
    if dates[0] == dates[-1]:
        daily_commits += increment - 1
    return f"{major}.{work_day}.{daily_commits}"


def release_version(root: Path | None = None) -> str:
    base = (root or Path(__file__).resolve().parent.parent).resolve()
    if (base / ".git").exists():
        return git_version(base)
    return json.loads((base / "version.json").read_text())["version"]


if __name__ == "__main__":
    print(release_version())
