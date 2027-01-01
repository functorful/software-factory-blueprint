#!/bin/sh
# OPERATOR STEP (P23, 0243). Run by Miguel once in each of the three accounts, when the report is in.
#
#   sh host/p23/7-cleanup.sh --dry-run
#   sh host/p23/7-cleanup.sh
#
# It deletes only what P23 made for the account it runs in: that account's folder in the exchange folder, its copy
# of the code, its test keys and state. It touches no real key, no ~/.ssh and no other .factory folder.
# It cannot remove the two test accounts, the test key in 1Password or 1Password's setting: it says so at the end.
. "$(dirname "$0")/common.sh"
args "$@"
case "$ME" in
    "$FACTORY_USER") mine="factory" ;;
    "$BUILD_USER") mine="build" ;;
    *) mine="operator" ;;
esac
say "Cleaning up for the account $ME."
for path in "$EXCHANGE/$mine" "$HOME/p23" "$HOME/.factory/p23"; do
    case "$path" in
        "$EXCHANGE/$mine"|"$HOME/p23"|"$HOME/.factory/p23") ;;
        *) stop "refusing to delete $path" ;;
    esac
    if [ "$mine" = "operator" ] && [ "$path" != "$EXCHANGE/$mine" ]; then
        continue  # in the operator's account P23 made nothing outside the exchange folder
    fi
    if [ -e "$path" ]; then run /bin/rm -rf "$path"; else say "   $path is not there."; fi
done
if [ "$mine" = "operator" ]; then
    say "Left for you, when all three accounts are cleaned:"
    say " - delete the folder $EXCHANGE if it is empty: rmdir $EXCHANGE"
    say " - 1Password: delete the SSH key item p23-test, and set Settings, Developer, SSH agent, 'Ask for approval' back to what it was"
    say " - delete the key file ~/p23-test-passphrase and ~/p23-test-passphrase.pub if 4-prompts.sh made them"
    say " - System Settings, Users & Groups: delete $FACTORY_USER and $BUILD_USER and choose to delete their home folders. Check the two names first"
    say " - the firewall rule goes at the next restart, or now with: sudo host/cell-firewall.sh uninstall"
fi
