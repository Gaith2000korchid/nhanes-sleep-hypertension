"""Verify effective runtime controls, not merely the configuration strings."""

import json
import os
import socket
from pathlib import Path

status = dict(
    line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line
)
assert os.geteuid() != 0
assert int(status["CapEff"].strip(), 16) == 0
assert status["NoNewPrivs"].strip() == "1"
interfaces = sorted(name for _, name in socket.if_nameindex())
assert interfaces == ["lo"]
assert not list(Path("/workspace").iterdir())
print(json.dumps({"status": "pass", "nonroot": True, "effective_capabilities": 0,
                  "no_new_privileges": True, "network_interfaces": interfaces,
                  "workspace_empty": True}, sort_keys=True))
