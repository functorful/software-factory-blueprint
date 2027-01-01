"""From compiled classes to the rows of a Java tree: runs `javap -v -p` over class files and hands the listings on.

Runs where a JDK is (the Java cell). It reads class files and never loads one.
"""

import os
import subprocess

from p24check import java, javap

START = "Classfile "
BATCH = 200


def listings(class_dir: str) -> list[str]:
    """One `javap -v -p` listing for each class file below a folder, in the order of the paths."""
    files = sorted(os.path.join(base, name) for base, _dirs, names in os.walk(class_dir) for name in names if name.endswith(".class"))
    found = []
    for at in range(0, len(files), BATCH):
        proc = subprocess.run(["javap", "-v", "-p", *files[at:at + BATCH]], capture_output=True, text=True, timeout=900)
        current: list[str] = []
        for line in proc.stdout.splitlines():
            if line.startswith(START) and current:
                found.append("\n".join(current))
                current = []
            current.append(line)
        if current:
            found.append("\n".join(current))
    return found


def classes(pairs: list[tuple[str, str]], tree: str) -> list[dict]:
    """The parsed classes of a tree. `pairs` are (folder of class files, source root), both below `tree`; a class's file is
    its source file as a path of the tree, or its class name when the source is not below the root."""
    found = []
    for class_dir, source_root in pairs:
        for listing in listings(os.path.join(tree, class_dir)):
            parsed = javap.parse(listing)
            if not parsed["class"]:
                continue
            package = parsed["class"].rpartition("/")[0]
            source = os.path.join(source_root, package, parsed["source"]) if parsed["source"] else ""
            parsed["file"] = source if source and os.path.isfile(os.path.join(tree, source)) else parsed["class"]
            found.append(parsed)
    return found


def rows(pairs: list[tuple[str, str]], tree: str) -> list[dict]:
    return java.rows(classes(pairs, tree))
