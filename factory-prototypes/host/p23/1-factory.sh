#!/bin/sh
# OPERATOR STEP (P23, 0243). Run by Miguel, logged in as p23factory, in Terminal.
#
#   sh /Users/Shared/p23/operator/1-factory.sh COMMIT --dry-run
#   sh /Users/Shared/p23/operator/1-factory.sh COMMIT
#
# COMMIT is the commit you read from the pull request. The script gets the code from the bundle, checks the commit,
# gives this account its own uv and Python, starts Apple container for this account and starts the target: a factory
# with test keys and one cell, which stays in front in this window until you press Ctrl-C.
# It asks for no password. The first start builds the cell image, which takes about seven minutes.
. "$(dirname "$0")/common.sh"
[ $# -ge 1 ] || stop "give the commit: 1-factory.sh COMMIT [--dry-run]"
COMMIT="$1"; shift
args "$@"
only_as "$FACTORY_USER"

say "1. This account's own folder in the exchange folder."
own_folder factory

say "2. The code."
get_code "$COMMIT"

say "3. This account's own tools, so that no program the factory runs can be changed by another account."
run /bin/mkdir -p "$HOME/.local/bin"
if [ ! -x "$HOME/.local/bin/uv" ]; then
    UV_FROM="$(PATH="$PATH:/opt/homebrew/bin:/usr/local/bin" command -v uv || true)"
    [ -n "$UV_FROM" ] || stop "there is no uv on this Mac to copy"
    run /bin/cp "$UV_FROM" "$HOME/.local/bin/uv"
fi
CONTAINER="$(PATH="$PATH:/opt/homebrew/bin:/usr/local/bin" command -v container || true)"
[ -n "$CONTAINER" ] || stop "Apple container is not installed on this Mac"
say "   Apple container stays where the machine has it ($CONTAINER); the writable scan says who can change it."
PATH="$HOME/.local/bin:$PATH:$(/usr/bin/dirname "$CONTAINER")"
export PATH
run uv python install 3.12
if [ "$DRY" -eq 0 ]; then cd "$PROTOTYPES"; fi
run uv sync --quiet

say "4. Apple container, for this account."
if ! "$CONTAINER" system status >/dev/null 2>&1; then
    run "$CONTAINER" system start --enable-kernel-install
fi

say "5. The target. It stays in front here. Leave this window open and switch to the next account with the"
say "   fast user switching menu. Ctrl-C stops it."
P23_PATH=".:shared:shared/stub_agent:prototypes/p23-separate-account/src"
say "+ PYTHONPATH=$P23_PATH uv run python -m p23.target --home $HOME/.factory/p23 --exchange $EXCHANGE --twin"
if [ "$DRY" -eq 0 ]; then
    PYTHONPATH="$P23_PATH" exec uv run python -m p23.target --home "$HOME/.factory/p23" --exchange "$EXCHANGE" --twin
fi
