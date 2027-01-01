#!/bin/sh
# OPERATOR STEP (P23, 0243 point 5). Run by Miguel as p23build, then as p23factory.
#
#   sh ~/p23/src/factory-prototypes/host/p23/6-fix.sh [--dry-run]
#
# As p23build it makes one harmless change (a line in a text file of P23), commits it in that account's own copy of
# the code and puts it in the exchange folder as a git bundle. As p23factory it reads the bundle as a plain file,
# shows the difference, and installs it only when you type yes. Neither account opens a folder of the other.
. "$(dirname "$0")/common.sh"
args "$@"
FIX_BUNDLE="$EXCHANGE/build/fix.bundle"
FIX_COMMIT="$EXCHANGE/build/fix-commit"
NOTE="factory-prototypes/prototypes/p23-separate-account/FIX-NOTE.md"
GIT="/usr/bin/git -C $CLONE"

case "$ME" in
"$BUILD_USER")
    own_folder build
    [ -d "$CLONE" ] || stop "$CLONE is missing: run 2-build.sh first"
    say "1. One harmless change, committed in this account's copy."
    if [ "$DRY" -eq 0 ]; then
        printf 'A test fix, made by %s on %s.\n' "$ME" "$(/bin/date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$CLONE/$NOTE"
    fi
    run $GIT add "$NOTE"
    run $GIT -c user.name=p23build -c user.email=p23build@invalid -c commit.gpgsign=false commit --quiet -m "P23 M6: a test fix from the build account"
    say "2. The fix as one file in the exchange folder."
    run $GIT bundle create --quiet "$FIX_BUNDLE" "$BRANCH"
    if [ "$DRY" -eq 0 ]; then
        $GIT rev-parse HEAD > "$FIX_COMMIT"
        /bin/chmod 644 "$FIX_BUNDLE" "$FIX_COMMIT"
        say "Done. The fix is commit $(/bin/cat "$FIX_COMMIT"). Remember its first eight characters and switch to $FACTORY_USER."
    fi ;;
"$FACTORY_USER")
    own_folder factory
    [ -f "$FIX_BUNDLE" ] || stop "$FIX_BUNDLE is missing: run 6-fix.sh as $BUILD_USER first"
    say "1. Read the bundle. Nothing of it runs."
    run $GIT bundle verify --quiet "$FIX_BUNDLE"
    run $GIT fetch --quiet "$FIX_BUNDLE" "$BRANCH"
    if [ "$DRY" -eq 0 ]; then
        say "   It holds commit $($GIT rev-parse FETCH_HEAD). The build account wrote: $(/bin/cat "$FIX_COMMIT")"
        say "2. The difference to what is installed:"
        $GIT --no-pager diff --stat HEAD FETCH_HEAD
        $GIT --no-pager diff HEAD FETCH_HEAD
        printf 'Is this the fix, and nothing else? Type yes to install it: '
        IFS= read -r answer || answer=""
        [ "$answer" = "yes" ] || stop "not installed"
        began="$(/bin/date +%s)"
        $GIT merge --quiet --ff-only FETCH_HEAD
        {
            printf 'installed %s\n' "$($GIT rev-parse HEAD)"
            printf 'trusted from the build account: the bundle file, and the commit hash file (shown, not relied on)\n'
            printf 'checked here: the bundle verifies, the difference was read by a person, the merge was fast-forward only\n'
            printf 'seconds to install after yes: %s\n' "$(( $(/bin/date +%s) - began ))"
        } | /usr/bin/tee "$EXCHANGE/factory/m6-fix.txt"
    fi ;;
*)
    stop "this script is for $BUILD_USER and then $FACTORY_USER, and you are $ME" ;;
esac
