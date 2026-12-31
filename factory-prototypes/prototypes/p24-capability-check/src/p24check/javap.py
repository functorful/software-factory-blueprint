"""Parse the text output of `javap -v -p` for a single class file.

Returns what each method refers to: method/field/class/string/invokedynamic
references with source line numbers, plus the bootstrap methods.
Standard library only; Python 3.11.
"""

import re

_KINDS = {"Method", "InterfaceMethod", "Field", "class", "String", "InvokeDynamic"}
_CALL_KINDS = {"Method", "InterfaceMethod", "InvokeDynamic"}

_MEMBER_NAME = re.compile(r"([\w$]+)\s*\(")
_CLINIT = re.compile(r"static\s*\{\s*\}\s*;")
_LNT_ENTRY = re.compile(r"line (\d+): (\d+)$")
_INSTR = re.compile(r"^\s*(\d+):\s+(\S+)")
_INVOKE_DYNAMIC = re.compile(r"#(\d+):([^:]*):(.*)")
_BS_INDEX = re.compile(r"^\s+(\d+):\s*#")
_BS_ARG = re.compile(r"^\s+#\d+\s+(.*)$")


def _is_member_header(stripped: str) -> bool:
    """A member header line, e.g. `public Demo();` or
    `int run(java.lang.String) throws java.lang.Exception;`.
    Instruction and bootstrap-argument lines also contain `(` and end with
    `;`, so they are excluded here and dispatched earlier."""
    if "(" not in stripped or not stripped.endswith(";"):
        return False
    if stripped.startswith("#") or stripped.startswith("descriptor:"):
        return False
    if _INSTR.match(stripped):        # `19: invokestatic ... ;`
        return False
    return True


def _split_ref(rest, cls):
    """Split `owner.name:descriptor` (name may be quoted, owner may be absent)."""
    if ":" in rest:
        spec, desc = rest.rsplit(":", 1)
    else:
        spec, desc = rest, ""
    if '"' in spec:
        i = spec.index('"')
        owner = spec[:i].rstrip(".")
        name = spec[i + 1:].rstrip('"')
    elif "." in spec:
        owner, name = spec.split(".", 1)
    else:
        name = spec
        owner = cls
    return owner, name, desc


def _line_for(lnt, offset):
    """Source line for an instruction offset: entry with the greatest
    offset that is not above `offset`; 0 when there is none."""
    best = 0
    best_off = -1
    for off, ln in lnt:
        if off <= offset and off > best_off:
            best_off, best = off, ln
    return best


_DECLARATION = re.compile(r"(?:^|\s)(?:class|interface|enum|record)\s")


def supers(declaration: str) -> list[str]:
    """The internal names after `extends` and `implements` in the first line of a listing, without type arguments."""
    plain, depth = [], 0
    for char in declaration:
        depth += (char == "<") - (char == ">")
        if depth == 0 and char != ">":
            plain.append(char)
    words = "".join(plain).replace(",", " ").split()
    start = min((words.index(word) for word in ("extends", "implements") if word in words), default=len(words))
    return [word.replace(".", "/") for word in words[start:] if word not in ("extends", "implements", "permits")]


def parse(text: str) -> dict:
    result = {"class": "", "source": "", "supers": [], "methods": [], "bootstrap": []}
    if not isinstance(text, str):
        return result

    cur = None            # current method being read
    in_code = False       # inside a Code: block
    in_lnt = False        # collecting LineNumberTable entries
    last_string = None    # nearest earlier String ref in this method
    in_boot = False
    bs = None
    in_args = False

    for raw in text.splitlines():
        stripped = raw.strip()

        # ---- BootstrapMethods block (before anything else: its argument
        # lines look like member headers) ----
        if in_boot:
            m = _BS_INDEX.match(raw)
            if m:
                bs = {"index": int(m.group(1)), "handles": []}
                result["bootstrap"].append(bs)
                in_args = False
                continue
            if stripped == "Method arguments:":
                in_args = True
                continue
            if in_args and bs is not None:
                m = _BS_ARG.match(raw)
                if m and m.group(1).startswith("REF_"):
                    arg = m.group(1).split(" ", 1)
                    rest = arg[1].strip() if len(arg) > 1 else ""
                    owner, name, desc = _split_ref(rest, result["class"])
                    bs["handles"].append(
                        {"owner": owner, "name": name, "descriptor": desc})
                continue
            # any other line ends the block
            in_boot = False
            bs = None
            in_args = False

        if stripped == "BootstrapMethods:":
            in_boot = True
            in_args = False
            bs = None
            cur = None
            in_code = in_lnt = False
            continue

        # ---- instruction lines of a Code: block (before member headers:
        # an instruction line can contain `(` and end with `;`) ----
        if in_code and cur is not None:
            m = _INSTR.match(raw)
            if m is None:
                pass
            elif "//" in raw:
                offset = int(m.group(1))
                comment = raw.split("//", 1)[1].strip()
                parts = comment.split(" ", 1)
                kind = parts[0]
                rest = parts[1].strip() if len(parts) > 1 else ""
                if kind in _KINDS:
                    ref = {"op": m.group(2), "kind": kind, "owner": "",
                           "name": "", "descriptor": "",
                           "line": offset,  # the offset for now: the line table comes after the code
                           "constant": ""}
                    if kind in ("Method", "InterfaceMethod", "Field"):
                        owner, name, desc = _split_ref(rest, result["class"])
                        ref["owner"] = owner
                        ref["name"] = name
                        ref["descriptor"] = desc
                        ref["constant"] = last_string or ""
                        if kind in _CALL_KINDS:
                            last_string = None
                    elif kind == "class":
                        ref["owner"] = rest
                        ref["constant"] = last_string or ""
                    elif kind == "String":
                        ref["constant"] = rest
                        last_string = rest
                    elif kind == "InvokeDynamic":
                        bm = _INVOKE_DYNAMIC.match(rest)
                        if bm:
                            ref["name"] = bm.group(2)
                            ref["descriptor"] = bm.group(3)
                            ref["bootstrap"] = int(bm.group(1))
                            ref["constant"] = last_string or ""
                            last_string = None
                    cur["refs"].append(ref)
                continue
            elif m.group(1).isdigit():
                # an instruction line without a usable comment
                continue

        # ---- class identity ----
        if not result["class"] and _DECLARATION.search(raw) and not raw.startswith(" "):
            result["supers"] = supers(raw)  # reviewer's addition: what the class extends and implements
        if stripped.startswith("this_class:"):
            m = re.search(r"//\s*(\S+)\s*$", raw)
            if m:
                result["class"] = m.group(1)
            cur = None
            in_code = in_lnt = False
            continue
        if stripped.startswith("SourceFile:"):
            m = re.search(r'"(.*)"', raw)
            result["source"] = m.group(1) if m else ""
            cur = None
            in_code = in_lnt = False
            continue

        # ---- code block boundaries ----
        if stripped == "Code:" and cur is not None:
            in_code = True
            in_lnt = False
            result["methods"].append(cur)
            continue
        if stripped == "LineNumberTable:" and in_code:
            in_lnt = True
            continue
        if in_lnt and cur is not None:
            m = _LNT_ENTRY.match(stripped)
            if m:
                cur["_lnt"].append((int(m.group(2)), int(m.group(1))))
                continue
            in_lnt = False

        # ---- descriptor lines ----
        if cur is not None and stripped.startswith("descriptor:"):
            cur["descriptor"] = stripped.split(":", 1)[1].strip()
            continue

        # ---- member headers (indented two spaces, `name(...)...;`) ----
        if _CLINIT.match(stripped):
            cur = {"name": "<clinit>", "descriptor": "", "line": 0,
                   "refs": [], "_lnt": []}
            in_code = in_lnt = False
            continue
        if _is_member_header(stripped):
            m = _MEMBER_NAME.search(stripped)
            name = m.group(1) if m else ""
            simple = result["class"].rsplit("/", 1)[-1]
            if simple and name == simple:
                name = "<init>"
            cur = {"name": name, "descriptor": "", "line": 0,
                   "refs": [], "_lnt": []}
            in_code = in_lnt = False
            continue
        # anything else (flags, stack=..., Exceptions: ..., etc.) is skipped

    for m in result["methods"]:
        lnt = m.pop("_lnt")
        m["line"] = min((ln for _, ln in lnt), default=0)
        for ref in m["refs"]:
            ref["line"] = _line_for(lnt, ref["line"])

    return result
