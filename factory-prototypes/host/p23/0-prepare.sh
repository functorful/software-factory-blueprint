#!/bin/sh
# OPERATOR STEP (P23, 0243). Run by Miguel in his own account, before the other accounts do anything.
#
#   host/p23/0-prepare.sh --dry-run    show what it would do
#   host/p23/0-prepare.sh              do it
#
# It checks that the two test accounts exist and are Standard users, makes the exchange folder /Users/Shared/p23,
# and puts the code there as one file (a git bundle) with the commit it holds. It asks for no password.
# It creates no account: add p23factory and p23build yourself in System Settings, Users & Groups.
. "$(dirname "$0")/common.sh"
args "$@"
not_as
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(/usr/bin/git -C "$HERE" rev-parse --show-toplevel)"

say "1. The two test accounts."
for user in "$FACTORY_USER" "$BUILD_USER"; do
    /usr/bin/id "$user" >/dev/null 2>&1 || stop "there is no account $user yet: add it in System Settings as a Standard user"
    if /usr/bin/dsmemberutil checkmembership -U "$user" -G admin | /usr/bin/grep -q "is a member"; then
        stop "$user is an administrator. P23 needs Standard users"
    fi
    say "   $user exists and is a Standard user."
done

say "2. The exchange folder: anyone may add to it, only an owner may change what is theirs."
run /bin/mkdir -p "$EXCHANGE"
run /bin/chmod 1777 "$EXCHANGE"
MAKES_EXCHANGE=1
own_folder operator

say "3. The code, as one file."
[ "$(/usr/bin/git -C "$REPO" rev-parse --abbrev-ref HEAD)" = "$BRANCH" ] || stop "this checkout is not on the branch $BRANCH"
[ -z "$(/usr/bin/git -C "$REPO" status --porcelain)" ] || stop "this checkout has changes that are not committed"
run /usr/bin/git -C "$REPO" bundle create --quiet "$BUNDLE" "$BRANCH"
say "4. The scripts the other two accounts start with. Each checks itself against the code once it has the code."
for script in common.sh 1-factory.sh 2-build.sh; do
    run /bin/cp "$HERE/$script" "$EXCHANGE/operator/$script"
done
if [ "$DRY" -eq 0 ]; then
    /usr/bin/git -C "$REPO" rev-parse HEAD > "$COMMIT_FILE"
    /bin/chmod 644 "$BUNDLE" "$COMMIT_FILE"
    say "Done. The commit is $(/bin/cat "$COMMIT_FILE")."
    say "Compare it with the commit the pull request shows, and give it to 1-factory.sh and 2-build.sh."
fi
