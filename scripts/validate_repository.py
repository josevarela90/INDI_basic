#!/usr/bin/env python3
"""Lightweight checks for secrets, required files, and tabular data."""

from pathlib import Path
import re
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md",
    "software/hri_app/indi_hri_app.py",
    "software/ros1_ws/src/oruga_control/src/oruga_base_node.cpp",
    "firmware/robot_oruga/robot_oruga_indoamerica.ino",
    "data/processed/motion_trials.csv",
]
SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
]


def main() -> int:
    errors = []
    for rel in REQUIRED:
        if not (ROOT / rel).exists():
            errors.append(f"Missing required file: {rel}")

    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".mp3", ".xlsx", ".pdf"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"Potential secret in {path.relative_to(ROOT)}")

    motion = pd.read_csv(ROOT / "data/processed/motion_trials.csv")
    if len(motion) != 10:
        errors.append(f"Expected 10 motion trials, found {len(motion)}")
    users = pd.read_csv(ROOT / "data/processed/user_trials.csv")
    if len(users) != 13:
        errors.append(f"Expected 13 anonymized user records, found {len(users)}")

    if errors:
        print("Repository validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Repository validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
