# Phase 12 — testing, robustness and integrity

Acceptance: synthetic integration and known-answer tests; real data separately in CI; Python statement/branch coverage on both supported interpreters (initial 60% combined floor, not a claim of full coverage); complete online and network-disabled offline Nextflow runs; missing/corrupt offline seed rejection before publication; trace identity and file integrity; preservation of all previous evidence. Coverage tool is a separately pinned test-only package, installed with no dependencies after locked synchronization, not part of the production runtime.

Offline execution uses a complete cache directory with exactly the six XPT files and six metadata sidecars. The task containers have network disabled, run as the invoking non-root CI user, drop Linux capabilities and disable privilege escalation. The Nextflow launcher must already be installed; NXF_OFFLINE avoids runtime retrieval. This does not claim that the host itself is disconnected or that the image can be built offline.

Negative tests modify disposable cache copies only. Never commit or upload those copies or raw work logs. Scientific hashes and tolerances are unchanged.

Status: implementation pending CI evidence.
