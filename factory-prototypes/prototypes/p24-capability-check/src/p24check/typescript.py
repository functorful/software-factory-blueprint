"""Report which capabilities a TypeScript/JavaScript source uses.

Token-based static check: never runs the code, only inspects the token
stream produced by ``adapters.test_runner.ts_scan``.
"""

from __future__ import annotations

from adapters.test_runner import ts_scan

NETWORK = "network"
PROCESS = "process"
FILES = "files"
DYNAMIC = "dynamic-code"
CREDENTIALS = "credentials"

_MODULE_TABLE = {
    NETWORK: {"net", "tls", "http", "https", "http2", "dgram", "dns",
              "undici", "axios", "node-fetch", "ws"},
    PROCESS: {"child_process", "cluster", "worker_threads"},
    FILES: {"fs", "fs/promises"},
    DYNAMIC: {"vm", "module"},
}

_NETWORK_GLOBALS = {"fetch", "XMLHttpRequest", "WebSocket", "EventSource"}
_DYNAMIC_GLOBALS = {"eval", "Function"}

_PROCESS_PROCESS = {"kill", "exit", "abort", "dlopen", "binding"}

_COMPUTED_BASES = {"globalThis", "process", "global"}


def _static_string(tok) -> bool:
    return tok is not None and tok.kind == ts_scan.STRING and tok.static


def _unquote(text: str) -> str:
    if len(text) >= 2 and text[0] in "\"'" and text[-1] == text[0]:
        text = text[1:-1]
    if text.startswith("node:"):
        text = text[len("node:"):]
    return text


def _at(toks, i):
    return toks[i] if 0 <= i < len(toks) else None


def uses(path: str, source: str) -> list[dict]:
    """Return one row per capability use, sorted and deduplicated."""
    try:
        toks = ts_scan.tokens(source)
    except Exception:
        return []

    rows: set[tuple[str, int, str, str]] = set()
    n = len(toks)

    def add(cap, tok, how, target):
        rows.add((cap, tok.line, how, target))

    for i, tok in enumerate(toks):
        prev1 = _at(toks, i - 1)
        prev2 = _at(toks, i - 2)
        next1 = _at(toks, i + 1)
        next2 = _at(toks, i + 2)
        next3 = _at(toks, i + 3)
        next4 = _at(toks, i + 4)

        # Rule 1: module names in from-imports, side-effect imports, require()/import().
        if _static_string(tok):
            name = _unquote(tok.text)
            hit = None
            if prev1 is not None and prev1.is_("from", "import"):
                hit = name
            elif (prev1 is not None and prev1.is_("(")
                  and prev2 is not None and prev2.is_("require", "import")):
                hit = name
            if hit:
                for cap, names in _MODULE_TABLE.items():
                    if hit in names:
                        add(cap, tok, "import", hit)
                        break
            continue

        if tok.kind != ts_scan.IDENT:
            continue

        text = tok.text
        preceded_by_dot = prev1 is not None and prev1.is_(".")
        via_globalthis = (preceded_by_dot and prev2 is not None
                          and prev2.kind == ts_scan.IDENT
                          and prev2.text == "globalThis")

        # Rule 2: require(<not a static string>) / import(<not a static string>).
        if text in ("require", "import") and not preceded_by_dot:
            if next1 is not None and next1.is_("(") and not _static_string(next2):
                add(DYNAMIC, tok, "dynamic", text)
            continue

        # Rules 3 and 5 (globalThis.X counts as the global itself).
        if not preceded_by_dot or via_globalthis:
            # Rule 3: network globals.
            if text in _NETWORK_GLOBALS:
                if next1 is not None and next1.is_("("):
                    target = text
                    if _static_string(next2):
                        target = f"{text} {_unquote(next2.text)}"
                    add(NETWORK, tok, "call", target)
                else:
                    add(NETWORK, tok, "attribute", text)

            # Rule 3: dynamic globals (only as calls).
            if text in _DYNAMIC_GLOBALS and next1 is not None and next1.is_("("):
                target = text
                if _static_string(next2):
                    target = f"{text} {_unquote(next2.text)}"
                add(DYNAMIC, tok, "call", target)

            # Rule 5: computed members on global objects.
            if text in _COMPUTED_BASES and next1 is not None and next1.is_("["):
                if next2 is None or not _static_string(next2):
                    add(DYNAMIC, tok, "dynamic", text + "[]")
                    continue

            # Rule 4: process.env / process.kill and friends.
            if text == "process" and next1 is not None and next1.is_("."):
                prop = next2
                if prop is not None and prop.kind == ts_scan.IDENT:
                    if prop.text == "env":
                        target = "process.env"
                        if next3 is not None and next3.is_(".") and next4 is not None \
                                and next4.kind == ts_scan.IDENT:
                            target = f"process.env.{next4.text}"
                        elif next3 is not None and next3.is_("[") and _static_string(next4):
                            target = f"process.env {_unquote(next4.text)}"
                        add(CREDENTIALS, tok, "attribute", target)
                    elif prop.text in _PROCESS_PROCESS:
                        add(PROCESS, tok, "attribute", f"process.{prop.text}")

    result = [
        {
            "capability": cap,
            "file": path,
            "unit": "<module>",
            "line": line,
            "how": how,
            "target": target,
        }
        for cap, line, how, target in sorted(rows, key=lambda r: (r[1], r[0], r[3]))
    ]
    return result
