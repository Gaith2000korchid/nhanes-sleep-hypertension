# Phase 12 — testing, robustness and integrity

Acceptance: synthetic integration and known-answer tests; real data separately in CI; Python statement/branch coverage on both supported interpreters (initial 60% combined floor, not a claim of full coverage); complete online and network-disabled offline Nextflow runs; missing/corrupt offline seed rejection before publication; trace identity and file integrity; preservation of all previous evidence. Coverage tool is a separately pinned test-only package, installed with no dependencies after locked synchronization, not part of the production runtime.

Offline execution uses a complete cache directory with exactly the six XPT files and six metadata sidecars. The task containers have network disabled, run as the invoking non-root CI user, drop Linux capabilities and disable privilege escalation. The Nextflow launcher must already be installed; NXF_OFFLINE avoids runtime retrieval. This does not claim that the host itself is disconnected or that the image can be built offline.

Negative tests modify disposable cache copies only. Never commit or upload those copies or raw work logs. Scientific hashes and tolerances are unchanged.

Status: implementation pending CI evidence.

Repository audit checks preserved Git blobs against the phase 11 local-documentation commit, including scientific R scripts, configuration and uv.lock; forbids tracked participant-data paths and credential-type filenames. This is a path policy, not a content-based secret scan. A runtime probe verifies non-root UID, zero effective capabilities, no-new-privileges and loopback-only network. Python runtime and dashboard packages are scanned by pinned pip-audit against the advisory service; findings are reported rather than silently ignored. An incomplete scan fails CI. Findings require review and may block security sign-off even if the scanner job completes. R packages and the system image are not covered by this Python advisory scan; no comprehensive penetration-test claim.

Initial CI #45 measured 65.6663% combined test coverage on both Python versions, 165 tests; the floor is now 65%. Real-data Python execution coverage is collected separately in CI. Additional aggregate fixture integration tests exercise the complete verification gate and reject altered or missing publications. Dashboard binds to loopback by default; updated Streamlit candidate changes AppTest path resolution, so tests now pass an absolute path without dropping any assertions.
