# Shared by the P23 operator scripts (0243, 0245). Sourced, not run.
# shellcheck shell=sh disable=SC2034
#
# Every script here is run by Miguel, in the account its header names. None is run by a build session or an agent.
# Each takes --dry-run, says what it will do before it does it, and stops at the first surprise.
set -eu
# macOS's own tools first: other tools on PATH behave differently, and another account may be able to change them.
PATH=/usr/bin:/bin:/usr/sbin:/sbin
export PATH
EXCHANGE="${P23_EXCHANGE:-/Users/Shared/p23}"
BRANCH="p23-separate-account"
FACTORY_USER="p23factory"
BUILD_USER="p23build"
BUNDLE="$EXCHANGE/operator/p23.bundle"
COMMIT_FILE="$EXCHANGE/operator/commit"
CLONE="$HOME/p23/src"
PROTOTYPES="$CLONE/factory-prototypes"
PROBE="prototypes/p23-separate-account/src/p23/probe.py"
ME="$(/usr/bin/id -un)"
DRY=0

say() { printf '%s\n' "$*"; }
stop() { say "STOP: $*" >&2; say "Nothing further was done. Tell the build session what you saw." >&2; exit 1; }
run() {  # print a command; run it unless this is a dry run
    say "+ $*"
    if [ "$DRY" -eq 0 ]; then "$@"; fi
}
args() {  # --dry-run is the only flag every script takes
    for arg in "$@"; do
        [ "$arg" = "--dry-run" ] && DRY=1
    done
    [ "$(/usr/bin/uname -s)" = "Darwin" ] || stop "this script is for macOS"
    return 0
}
only_as() {  # $1: the account this script is for
    [ "$ME" = "$1" ] || stop "this script is for the account $1, and you are $ME"
}
not_as() {  # the operator's scripts run in the operator's own account, whatever it is called
    case "$ME" in "$FACTORY_USER"|"$BUILD_USER") stop "this script is for your own account, and you are $ME" ;; esac
}
own_folder() {  # this account's own subfolder of the exchange folder: readable by all, writable by its owner
    if [ ! -d "$EXCHANGE" ]; then
        # 0-prepare.sh makes the folder itself; in its dry run the folder was only announced, not made
        if [ "${MAKES_EXCHANGE:-0}" -eq 1 ] && [ "$DRY" -eq 1 ]; then
            say "  (dry run: $EXCHANGE does not exist yet; the real run makes it in the step above)"
        else
            stop "$EXCHANGE is missing: run 0-prepare.sh in your own account first"
        fi
    fi
    if [ -e "$EXCHANGE/$1" ] && [ "$(/usr/bin/stat -f %Su "$EXCHANGE/$1")" != "$ME" ]; then
        stop "$EXCHANGE/$1 exists and belongs to $(/usr/bin/stat -f %Su "$EXCHANGE/$1"), not to $ME"
    fi
    run /bin/mkdir -p "$EXCHANGE/$1"
    run /bin/chmod 755 "$EXCHANGE/$1"
}
get_code() {  # $1: the commit Miguel read from the pull request. A bundle is a plain file: nothing of its owner's runs here.
    [ -f "$BUNDLE" ] || stop "$BUNDLE is missing: run 0-prepare.sh in your own account first"
    if [ -d "$CLONE" ]; then
        say "$CLONE is already there; it is checked, not fetched again."
    else
        run /bin/mkdir -p "$HOME/p23"
        run /usr/bin/git clone --quiet --branch "$BRANCH" "$BUNDLE" "$CLONE"
    fi
    if [ "$DRY" -eq 0 ]; then
        have="$(/usr/bin/git -C "$CLONE" rev-parse HEAD)"
        [ "$have" = "$1" ] || stop "the code is at commit $have, and you gave $1"
        say "The code is at the commit you gave."
        # This script came from the operator's folder, before there was any code to check it against.
        for script in "$0" "$(/usr/bin/dirname "$0")/common.sh"; do
            /usr/bin/cmp -s "$script" "$PROTOTYPES/host/p23/$(/usr/bin/basename "$script")" \
                || stop "$script is not the one in that commit"
        done
        say "This script is the one in that commit."
    fi
}
