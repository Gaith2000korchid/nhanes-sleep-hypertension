"""Report scanner metadata and verify whether a hit comes from a public Git digest.

Never print matched text or scanner fingerprints. This step does not suppress findings.
"""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def main():
    report = json.loads(Path(sys.argv[1]).read_text())
    for name, items in report["results"].items():
        lines = Path(name).read_text().splitlines()
        for item in items:
            line = lines[item["line_number"] - 1]
            public_digest = False
            if name == "docs/evidence/phase13/audit.json":
                match = re.fullmatch(r'\s*"([^"]+)": "([a-f0-9]{40})",?', line)
                if match:
                    path, digest = match.groups()
                    data = json.loads(Path(name).read_text())
                    if data["historical_evidence_git_blobs"].get(path) == digest:
                        expected = subprocess.check_output(
                            ["git", "rev-parse", data["baseline_commit"] + ":" + path],
                            text=True,
                        ).strip()
                        if expected == digest:
                            public_digest = any(
                                hashlib.sha1(digest[i:j].encode()).hexdigest()
                                == item["hashed_secret"]
                                for i in range(len(digest)) for j in range(i + 1, len(digest) + 1)
                            )
            print("SECRET_DIAGNOSTIC", json.dumps({
                "path": name, "line": item["line_number"], "type": item["type"],
                "verified_public_git_digest": public_digest,
            }, sort_keys=True))


if __name__ == "__main__":
    main()
