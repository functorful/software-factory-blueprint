"""The names, numbers and conditions of P24 (0260, 0263, 0269). Nothing here depends on a result."""

from __future__ import annotations

from p24 import HOME

SONNET, OPUS = "claude-sonnet-5-6", "claude-opus-5-6"  # builder agent and reviewer agent (0260)
EFFORT = "medium"
CAP_USD, PILOT_CAP_USD = 15.0, 2.0  # approved by the operator on 2026-12-31
PRICES_CHECKED = "2026-12-31"
RUNTIME = "apple-container"
PILOT, RUN = PAID = "p24-pilot", "p24-run"
SEED = 24
SETTINGS = HOME / "settings.json"

PRODUCT = "glacier-backup"
PRODUCT_COMMIT = "38f9e94"
# `git rev-parse 38f9e94^{tree}` in a clone of github.com/functorful/glacier-backup: what the cell image is built from.
PRODUCT_TREE = "b2a070ef26e7ec73ce75b4c5e707df9969148a7a"
JDK_URL = "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jdk_aarch64_linux_hotspot_21.0.13.1_2.tar.gz"
JDK_SHA256 = "8c72816a6b308842d5ed1f13e5826b69c567da4784f7238d7e800efa71fe54b1"
GRADLE_URL = "https://services.gradle.org/distributions/gradle-9.4.0-bin.zip"
GRADLE_SHA256 = "60ea723356d81263e8002fec0fcf9e2b0eee0c0850c7a3d7ab0a63f2ccc601f3"

SPECS_PLAIN = ("ls-sort-size", "ls-readable-sizes", "ls-total-line", "ls-storage-class", "restore-status-summary", "retry-message")
SPECS_NEW = ("ls-output-file", "ls-pager", "ls-default-prefix", "ls-compare-local")
SPECS = (*SPECS_PLAIN, *SPECS_NEW)
TRIES = 2  # of each spec, on Sonnet, one try and no retry (0263)

# The public histories (0263): read from bare clones in `.factory/p24/histories/`, never run. `since` is where the scored set
# starts; what is older is practice. The heads are what the clones held on 2026-12-31.
HISTORIES = {
    "markdown": {"url": "https://github.com/Python-Markdown/markdown.git", "head": "448dda53d37dc8ff897bce96a35aeb444cf3fcdc",
                 "since": "2015-01-01", "language": "python", "source": ("markdown/",)},
    "jsoup": {"url": "https://github.com/jhy/jsoup.git", "head": "d90d57521d931db7bf7ee464a4c0a1a9293db088",
              "since": "2020-01-01", "language": "java", "source": ("src/main/java/",)},
    "commons-cli": {"url": "https://github.com/apache/commons-cli.git", "head": "bc5e8591eb97f6ec3234a6b7ac824eab7559d258",
                    "since": "2010-01-01", "language": "java", "source": ("src/main/java/", "src/java/")},
}
PRACTICE_HISTORIES = {
    "commons-compress": {"url": "https://github.com/apache/commons-compress.git", "head": "2336ed171aad62d9ee93993b62149813912f9f84",
                         "since": "", "language": "java", "source": ("src/main/java/",)},
}
