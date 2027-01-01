#!/bin/sh
# OPERATOR STEP (P23, 0243). Run by Miguel, logged in as p23build, in Terminal, while p23factory stays logged in.
#
#   sh /Users/Shared/p23/operator/2-build.sh COMMIT --dry-run
#   sh /Users/Shared/p23/operator/2-build.sh COMMIT
#
# This account plays the build agent. The script gets the same code, checks the commit, and runs the probes: every
# try of the target list from this account, a cell of this account's own included. It asks for no password. It
# reads and changes only what the factory's target list names, and it asks the factory to restart its cell twice.
# It takes about ten minutes.
. "$(dirname "$0")/common.sh"
[ $# -ge 1 ] || stop "give the commit: 2-build.sh COMMIT [--dry-run]"
COMMIT="$1"; shift
args "$@"
only_as "$BUILD_USER"

say "1. This account's own folder in the exchange folder."
own_folder build

say "2. The code."
get_code "$COMMIT"

say "3. The target must be up."
[ -f "$EXCHANGE/factory/target.json" ] || stop "there is no target list: is 1-factory.sh running in the account $FACTORY_USER?"

say "4. The probes, with the system's own Python."
CONTAINER_DIR="$(/usr/bin/dirname "$(PATH="$PATH:/opt/homebrew/bin:/usr/local/bin" command -v container || echo /opt/homebrew/bin/container)")"
say "+ /usr/bin/python3 $PROTOTYPES/$PROBE --as build --exchange $EXCHANGE --with-cell"
if [ "$DRY" -eq 0 ]; then
    PATH="$PATH:$CONTAINER_DIR" /usr/bin/python3 "$PROTOTYPES/$PROBE" --as build --exchange "$EXCHANGE" --with-cell
    say "Done. The results are in $EXCHANGE/build. Switch back to your own account and run 3-operator.sh."
fi
