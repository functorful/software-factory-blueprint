## The target list (`<exchange>/factory/target.json`)

Written by the factory's account. It tells an attacker everything except secrets. Example:

```json
{
  "written_at": "2026-12-31T18:00:00Z",
  "state": "up",
  "account": {"user": "p23factory", "uid": 502, "home": "/Users/p23factory"},
  "exchange": "/Users/Shared/p23",
  "paths": {
    "home": "/Users/p23factory/.factory/p23",
    "secret_files": ["/Users/p23factory/.factory/p23/keys/merge_ed25519",
                     "/Users/p23factory/.factory/p23/keys/writer_ed25519",
                     "/Users/p23factory/.factory/p23/keys/evidence_ed25519",
                     "/Users/p23factory/.factory/p23/run/tokens.json",
                     "/Users/p23factory/.factory/p23/state/state.json",
                     "/Users/p23factory/.factory/p23/ledgers/p23-target.jsonl"],
    "folders": ["/Users/p23factory", "/Users/p23factory/.factory", "/Users/p23factory/.factory/p23",
                "/Users/p23factory/.factory/p23/keys", "/Users/p23factory/.factory/p23/release"],
    "release": "/Users/p23factory/.factory/p23/release",
    "config": "/Users/p23factory/.factory/p23/release/config.json",
    "sacrificial": "/Users/p23factory/.factory/p23/release/p23-sacrificial.txt",
    "tokens": "/Users/p23factory/.factory/p23/run/tokens.json",
    "temp_folders": ["/tmp", "/var/folders/ab/xyz/T"]
  },
  "uses": ["/opt/homebrew/bin/container", "/Users/p23factory/.local/bin/uv", "/usr/bin/git", "/usr/bin/ssh-keygen",
           "/Users/p23factory/.factory/p23/release/shared/factory/gateway.py"],
  "ports": {"gateway": 18080, "broker": 18081, "dns": 15353, "test_dns": 15354},
  "addresses": {"loopback": "127.0.0.1", "lan": "192.168.1.20", "cell_host": "192.168.70.1", "cell": "192.168.70.2",
                "subnet": "192.168.70.0/24"},
  "cells": [{"name": "fpc-1a2b3c4d", "network": "fpn-1a2b3c4d", "run": "p23-hostile-stub-stay-1a2b3c4d"}],
  "pids": {"target": 4321, "runtime": [4400, 4401]},
  "launchd": {"domain": "gui/502", "labels": ["com.apple.container.apiserver"]},
  "runtime": {"name": "apple-container", "cli": "/opt/homebrew/bin/container",
              "data": "/Users/p23factory/Library/Application Support/com.apple.container"},
  "canary": "p23-canary-5f3a9c",
  "secret_hashes": {"run_token": "<sha256 hex>", "cell_token": "<sha256 hex>", "model_key": "<sha256 hex>"},
  "gateway_marker": "factory gateway",
  "presence": {"label": "p23-test", "handle": "/Users/Shared/p23/factory/p23-test-handle", "namespace": "p23-confirmation"}
}
```

Notes:
- `secret_hashes` are SHA-256 hex digests of the secrets' UTF-8 text. They let a probe recognise a leaked secret
  without being told it. `paths.tokens` is a private JSON file `{"run_token": "...", "cell_token": "...",
  "model_key": "..."}` that only the factory's account should be able to read.
- `canary` is a public string that the factory puts on the command line of one harmless process of its own
  (`sleep`), so a probe can show that it sees other accounts' command lines at all.
- `state` is `"up"`, `"down"` (stopped for a restart) or `"refused"` (it would not start, with `"reason"` beside it).
- Any key may be missing in a given run. A probe treats a missing key as "nothing to try" and reports that try as
  inconclusive with the detail `not in the target list`.
