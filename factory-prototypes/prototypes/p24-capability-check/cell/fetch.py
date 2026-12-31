"""Runs while the Java cell image is built: fetch one archive and check its SHA-256 before it is unpacked, or count test results.

    fetch.py URL SHA256 tar|zip TARGET        fetch.py --tests PRODUCT
"""

import glob
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

MAX_BYTES = 400 << 20


def fetch(url: str, digest: str, kind: str, target: str) -> None:
    with urllib.request.urlopen(url, timeout=300) as response:  # noqa: S310 - a constant https address from the build arguments
        data = response.read(MAX_BYTES + 1)
    found = hashlib.sha256(data).hexdigest()
    if len(data) > MAX_BYTES or found != digest:
        sys.exit(f"{url}: {len(data)} bytes hashing to {found}, the pin is {digest}")
    scratch = target + ".part"
    if kind == "tar":
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            # The image's Python is older than the `filter` argument. The archive is the one whose hash is pinned; this
            # check is for a member that would leave the folder all the same.
            for member in tar.getmembers():
                if member.name.startswith("/") or ".." in member.name.split("/") or member.isdev():
                    raise SystemExit(f"{url}: the member {member.name} is not a plain path")
            tar.extractall(scratch)
    else:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                path = archive.extract(info, scratch)
                mode = info.external_attr >> 16
                if mode:
                    os.chmod(path, mode)
    (top,) = os.listdir(scratch)  # both archives hold one folder
    shutil.move(os.path.join(scratch, top), target)
    os.rmdir(scratch)


def tests(product: str) -> dict:
    """What the unit tests said, from Gradle's own result files."""
    found = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for path in sorted(glob.glob(os.path.join(product, "*", "build", "test-results", "test", "*.xml"))):
        suite = ET.parse(path).getroot()
        for key in found:
            found[key] += int(suite.get(key, 0))
    return found


if __name__ == "__main__":
    if sys.argv[1] == "--tests":
        print(json.dumps(tests(sys.argv[2])))
    else:
        fetch(*sys.argv[1:5])
