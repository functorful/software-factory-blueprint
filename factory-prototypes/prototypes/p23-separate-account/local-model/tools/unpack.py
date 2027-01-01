"""Write the files of a local-model reply (`FILE: path` followed by a fenced block) under a folder, for review.

    python3 unpack.py <reply.md> <output folder>
"""
import pathlib
import re
import sys

reply, out = pathlib.Path(sys.argv[1]).read_text(), pathlib.Path(sys.argv[2])
found = re.findall(r"FILE:\s*`?([^\n`]+)`?\s*\n+```[a-zA-Z0-9]*\n(.*?)\n```", reply, re.DOTALL)
for name, text in found:
    path = out / name.strip()
    assert out.resolve() in path.resolve().parents, name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n")
    print(f"{path}  {len(text.splitlines())} lines")
if not found:
    print("no files found in the reply")
