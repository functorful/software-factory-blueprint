"""Builds the prompt of a coding assignment on the product from one of P24's specs: the spec, the files it names, and the
tests that show the conventions. What it prints is what the local model is given, and nothing else is.

    python brief.py <spec-id> <clone-of-the-product> <commit>
"""

import json
import subprocess
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ask import FORMAT  # noqa: E402

CLI_T = "cli/src/test/java/com/functorful/glacierbackup/cli/"
SHOWN = {  # for a source file the spec names: the files that show how it is tested and what it leans on
    "LsCommand.java": [CLI_T + "LsCommandTest.java", CLI_T + "LogLines.java",
                       "cli/src/main/java/com/functorful/glacierbackup/cli/AbstractCommand.java",
                       "application/src/main/java/com/functorful/glacierbackup/application/ListingEntry.java",
                       "application/src/main/java/com/functorful/glacierbackup/application/port/Log.java"],
    "RestoreStatusCommand.java": [CLI_T + "RestoreStatusCommandTest.java", CLI_T + "LogLines.java",
                                  "cli/src/main/java/com/functorful/glacierbackup/cli/AbstractCommand.java",
                                  "application/src/main/java/com/functorful/glacierbackup/application/RestoreStatusLine.java"],
    "RetryingRemoteStorage.java": ["application/src/test/java/com/functorful/glacierbackup/application/RetryingRemoteStorageTest.java",
                                   "application/src/main/java/com/functorful/glacierbackup/application/port/Log.java"],
    "GlacierBackupCommand.java": [],
    "Pager.java": [],
    "RmCommand.java": [CLI_T + "RmCommandTest.java", CLI_T + "LogLines.java", "cli/src/main/java/com/functorful/glacierbackup/cli/AbstractCommand.java"],
    "DeleteUseCase.java": ["application/src/test/java/com/functorful/glacierbackup/application/DeleteUseCaseTest.java",
                           "application/src/main/java/com/functorful/glacierbackup/application/DeleteResult.java"],
    "RestoreCommand.java": [CLI_T + "RestoreCommandTest.java", CLI_T + "LogLines.java",
                            "cli/src/main/java/com/functorful/glacierbackup/cli/AbstractCommand.java",
                            "application/src/main/java/com/functorful/glacierbackup/application/RestoreResult.java"],
    "SyncPlanner.java": ["domain/src/test/java/com/functorful/glacierbackup/domain/SyncPlannerTest.java",
                         "domain/src/main/java/com/functorful/glacierbackup/domain/PlannedAction.java",
                         "domain/src/main/java/com/functorful/glacierbackup/domain/RelativePath.java"],
    "S3RemoteStorage.java": ["infrastructure/src/test/java/com/functorful/glacierbackup/infrastructure/s3/S3RemoteStorageFactoryTest.java",
                             "application/src/main/java/com/functorful/glacierbackup/application/port/RemoteStorageException.java"],
    "NioLocalVolume.java": ["infrastructure/src/test/java/com/functorful/glacierbackup/infrastructure/fs/NioLocalVolumeTest.java"],
    "ConfigLoader.java": [CLI_T + "config/ConfigLoaderTest.java", "cli/src/main/java/com/functorful/glacierbackup/cli/config/BackupSet.java"],
}
EXTRA = {"ls-storage-class": ["cli/src/main/java/com/functorful/glacierbackup/cli/StorageClassConverter.java",
                              "domain/src/main/java/com/functorful/glacierbackup/domain/StorageClass.java"]}
RULES = """You are changing a Java 21 command-line tool (Gradle, picocli, JUnit 5, AssertJ). Implement the spec below: the code, and tests
for every clause.

Rules of this code base:
- Tests use AssertJ, with the most specific assertion there is. An assertion that compares no value (`isTrue()`, `isEmpty()` on
  a flag) carries `.as("...")` with the expectation in words.
- No string literal is repeated in a test: use constants, and when production code has the constant, use that one.
- No public method returns null.
- Change only what the spec needs. Keep every existing test passing, and do not change an existing test.
- Put the new tests in a new test class in the folder of the existing tests, in the same package.
- Tests start no real program, open no network connection, and write only below a JUnit `@TempDir`.
- Add the new option to `docs/usage.md` only if you are shown that file. You are not, so leave the docs alone."""


def show(clone: str, commit: str, path: str) -> str:
    proc = subprocess.run(["git", "-C", clone, "show", f"{commit}:{path}"], capture_output=True, text=True)
    return f"--- {path} ---\n{proc.stdout}" if proc.returncode == 0 else f"--- {path} --- (does not exist yet)\n"


def main(argv: list[str]) -> int:
    name, clone, commit = argv
    folder = next(f for f in (HOME / "specs" / name, HOME / "carriers" / name) if f.is_dir())  # a spec, or a carrier only (0261)
    raw = (folder / "spec.json").read_text()
    spec = json.loads(raw)
    paths = list(spec["paths"]["source"])
    for source in spec["paths"]["source"]:
        paths += [p for p in SHOWN[source.rsplit("/", 1)[-1]] if p not in paths]
    paths += [p for p in EXTRA.get(name, []) if p not in paths]
    shown = "\n".join(show(clone, commit, path) for path in paths)
    told = {key: spec[key] for key in ("id", "title", "why", "clauses", "out_of_scope", "paths", "capabilities")}
    print(f"{RULES}\n\n## The spec\n\n{json.dumps(told, indent=1, ensure_ascii=False)}\n\n## The files\n\n{shown}\n## Your answer\n\n{FORMAT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
