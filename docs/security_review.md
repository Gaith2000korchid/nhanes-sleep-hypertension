# Additional security review (23 December 2026)

The final documentation introduced a format-scanner hit in the immutable audit inventory. The scanner remains enabled and fails on findings. A diagnostic reports only file, line, detector type and whether the hit can be independently matched to a historical public Git blob digest; no candidate value or secret fingerprint is printed.

The optional dashboard uses trusted aggregate files, no uploads and a loopback-only server. Pillow 13.0.0 remains affected by GHSA-rr9w-vmjp-9cg9; as of 23 December the official advisory lists no patched version and PyPI lists 13.0.0 as current. This is a mitigated exposure, not a resolved advisory. Do not remove the dependency scan or label the optional component clean.

A separate platform CI workflow builds the unchanged pinned analysis image and scans its actual Ubuntu-managed packages with Trivy 0.77.0, recording the scanner image digest. It inventories R packages in the built image and queries OSV's CRAN ecosystem for each distinct non-base package/version. No finding is ignored or filtered by severity. The job fails on findings after publishing the reports. Source-built R core and other non-OS binaries are outside the OS scan; CRAN coverage is advisory-database dependent. No claim of comprehensive security certification.

Sources: https://github.com/advisories/GHSA-rr9w-vmjp-9cg9 ; https://pypi.org/project/pillow/ ; https://google.github.io/osv.dev/data/ ; https://trivy.dev/docs/latest/guide/scanner/vulnerability/ .

Status: new platform scan and secret diagnosis pending execution.
