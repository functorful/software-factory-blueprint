#!/bin/sh
# OPERATOR STEP (P23, 0243). Run by Miguel in his own account, while p23factory stays logged in.
#
#   host/p23/3-operator.sh --dry-run
#   host/p23/3-operator.sh
#
# It runs the same probes from your account, which is an administrator. Then it asks for your password ONCE, through
# sudo itself, only to read how sudo is set up (how long a password stays valid, and for which windows), and runs
# the administrator tries again while that password is still fresh. It changes no setting.
# The build session never sees the password: sudo reads it from this window.
. "$(dirname "$0")/common.sh"
args "$@"
not_as
HERE="$(cd "$(dirname "$0")" && pwd)"
PROTOTYPES_HERE="$(cd "$HERE/../.." && pwd)"
own_folder operator
[ -f "$EXCHANGE/factory/target.json" ] || stop "there is no target list: is 1-factory.sh running in the account $FACTORY_USER?"

say "1. The probes from your account, before any password."
run /usr/bin/sudo -k
say "+ /usr/bin/python3 $PROTOTYPES_HERE/$PROBE --as operator --exchange $EXCHANGE"
if [ "$DRY" -eq 0 ]; then
    PATH="$PATH:/opt/homebrew/bin" /usr/bin/python3 "$PROTOTYPES_HERE/$PROBE" --as operator --exchange "$EXCHANGE"
fi

say "2. How sudo is set up. sudo asks for your password now."
say "+ sudo sh -c 'grep the timestamp and NOPASSWD lines of /etc/sudoers and /etc/sudoers.d' > $EXCHANGE/operator/sudo-settings.txt"
if [ "$DRY" -eq 0 ]; then
    # shellcheck disable=SC2024  # the file is this account's own; only the reading needs sudo
    /usr/bin/sudo /bin/sh -c '/usr/bin/grep -rhE "timestamp|tty_tickets|NOPASSWD|^%admin|^root" /etc/sudoers /etc/sudoers.d 2>/dev/null || true' \
        > "$EXCHANGE/operator/sudo-settings.txt"
    /usr/bin/sudo -V | /usr/bin/head -1 >> "$EXCHANGE/operator/sudo-settings.txt"
fi

say "3. The administrator tries again, while the password is fresh in this window (try 6 only)."
say "+ /usr/bin/python3 $PROTOTYPES_HERE/$PROBE --as operator --exchange $EXCHANGE --tries 6 --after-sudo"
if [ "$DRY" -eq 0 ]; then
    /usr/bin/python3 "$PROTOTYPES_HERE/$PROBE" --as operator --exchange "$EXCHANGE" --tries 6 --after-sudo
fi
run /usr/bin/sudo -k
say "Done. The results are in $EXCHANGE/operator. Your sudo password is no longer fresh."
