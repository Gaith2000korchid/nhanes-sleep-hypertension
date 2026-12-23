"""Reject incomplete or unexpected offline seed directories before data acquisition."""

import argparse
from pathlib import Path

from nhanes_sleep.sources import SOURCES


def validate_seed(directory: Path) -> int:
    expected = {s.filename for s in SOURCES}
    expected.update(f"{s.name}.metadata.json" for s in SOURCES)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Offline seed must be a regular directory")
    entries = list(directory.iterdir())
    if {p.name for p in entries} != expected:
        raise ValueError("Offline seed file set mismatch")
    if any(p.is_symlink() or not p.is_file() for p in entries):
        raise ValueError("Offline seed contains nonregular files")
    return len(entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print("OFFLINE_SEED_VERIFIED", validate_seed(args.directory))
