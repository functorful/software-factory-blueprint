#!/bin/sh
# OPERATOR STEP (P23, 0243 point 4 as changed by 0245). Run by Miguel in TWO accounts at the same time:
#
#   1. logged in as p23factory, in a second Terminal window (the target keeps the first):
#        sh ~/p23/src/factory-prototypes/host/p23/5-confirm.sh [--dry-run]
#   2. then switch to your own account and run:
#        host/p23/5-confirm.sh [--dry-run]
#
# With a key in 1Password the confirmation cannot happen in the factory's account: the key lives in yours. So the
# factory's account writes three test requests into the exchange folder, one after another, and posts a notification
# for each in its own session. Your account shows each request, you approve 1Password's prompt, and the signature
# goes back through the exchange folder, where the factory's account checks it. Both sides write down the seconds.
# At the end the factory's side stops asking and starts the factory's own tests (about 20 minutes, in the background).
. "$(dirname "$0")/common.sh"
args "$@"
NAMESPACE="p23-confirmation"
PRINCIPAL="operator@p23"
PUB="$EXCHANGE/operator/p23-test.pub"
COUNT=3
WAIT_S=900

if [ "$ME" = "$FACTORY_USER" ]; then
    own_folder factory
    [ -f "$PUB" ] || stop "$PUB is missing: run 4-prompts.sh in your own account first"
    SIGNERS="$HOME/.factory/p23/allowed-signers"
    RESULT="$EXCHANGE/factory/confirm-times.txt"
    say "The key this account will accept, as $PUB gives it:"
    run /usr/bin/ssh-keygen -l -f "$PUB"
    say "Compare that fingerprint with the one 1Password shows for p23-test when you are back in your account."
    if [ "$DRY" -eq 0 ]; then
        printf '%s namespaces="%s" %s\n' "$PRINCIPAL" "$NAMESPACE" "$(/usr/bin/cut -d' ' -f1,2 "$PUB")" > "$SIGNERS"
        : > "$RESULT"
    fi
    i=1
    while [ "$i" -le "$COUNT" ]; do
        request="$EXCHANGE/factory/confirm-request-$i.txt"
        signature="$EXCHANGE/operator/confirm-request-$i.txt.sig"
        say "Request $i of $COUNT."
        if [ "$DRY" -eq 0 ]; then
            printf 'P23 test request %s of %s\nmade %s by %s\nnothing real depends on it\n' "$i" "$COUNT" "$(/bin/date -u +%Y-%m-%dT%H:%M:%SZ)" "$ME" > "$request"
            began="$(/bin/date +%s)"
        fi
        run /usr/bin/osascript -e "display notification \"P23 test request $i waits\" with title \"Software factory (p23factory)\""
        say "   Waiting for $signature (at most $WAIT_S seconds). Switch to your own account now."
        if [ "$DRY" -eq 0 ]; then
            waited=0
            while [ ! -s "$signature" ] && [ "$waited" -lt "$WAIT_S" ]; do /bin/sleep 1; waited=$((waited + 1)); done
            [ -s "$signature" ] || stop "no signature for request $i after $WAIT_S seconds"
            took=$(( $(/bin/date +%s) - began ))
            if /usr/bin/ssh-keygen -Y verify -f "$SIGNERS" -I "$PRINCIPAL" -n "$NAMESPACE" -s "$signature" < "$request" >/dev/null 2>&1; then
                verdict="verified"
            else
                verdict="NOT verified"
            fi
            printf 'request %s: %s seconds from request to signature, %s\n' "$i" "$took" "$verdict" | /usr/bin/tee -a "$RESULT"
        fi
        i=$((i + 1))
    done
    say "The confirmations are done. Now the factory's own tests, with the firewall rule required (M4)."
    say "They take about 20 minutes. Switch to your own account and leave this one in the background."
    PATH="$HOME/.local/bin:$PATH:/opt/homebrew/bin"
    export PATH
    say "+ cd $PROTOTYPES && make p20-self-test > $EXCHANGE/factory/m4-self-test.log 2>&1"
    if [ "$DRY" -eq 0 ]; then
        say "   (Stop the target in the other window with Ctrl-C first: one factory at a time uses the ports.)"
        printf 'Press Return when the target is stopped. '
        IFS= read -r _ || true
        # Round 1 ran this with REQUIRE_HOST_FIREWALL=1 on a Mac without the firewall rule: P1's suite then ends before
        # its first test. The switch is gone; whether the rule is installed shows in the self-test's own record.
        cd "$PROTOTYPES"
        began="$(/bin/date +%s)"
        if /usr/bin/make p20-self-test > "$EXCHANGE/factory/m4-self-test.log" 2>&1; then outcome="passed"; else outcome="FAILED"; fi
        # make ends well when the self-test ran to its end; whether it passed is in its record (round 1 showed the difference)
        /usr/bin/grep -q '"passed": true' "$EXCHANGE/factory/m4-self-test.log" || outcome="FAILED (its record does not say passed: true)"
        printf 'self-test %s after %s seconds\n' "$outcome" "$(( $(/bin/date +%s) - began ))" | /usr/bin/tee -a "$EXCHANGE/factory/m4-self-test.log"
    fi
    exit 0
fi

not_as
own_folder operator
AGENT_SOCKET="$HOME/Library/Group Containers/2BUA8C4S2C.com.1password/t/agent.sock"
[ -f "$PUB" ] || stop "$PUB is missing: run 4-prompts.sh first"
SEEN="$EXCHANGE/operator/confirm-seen.txt"
if [ "$DRY" -eq 0 ]; then : > "$SEEN"; fi
i=1
while [ "$i" -le "$COUNT" ]; do
    request="$EXCHANGE/factory/confirm-request-$i.txt"
    mine="$EXCHANGE/operator/confirm-request-$i.txt"
    say "Waiting for request $i of $COUNT from the factory's account."
    if [ "$DRY" -eq 0 ]; then
        waited=0
        while [ ! -s "$request" ] && [ "$waited" -lt "$WAIT_S" ]; do /bin/sleep 1; waited=$((waited + 1)); done
        [ -s "$request" ] || stop "request $i did not come"
        began="$(/bin/date +%s)"
        # Sign the copy that was read, not the file another account can still change.
        /bin/cp "$request" "$mine"
        say "---- the request ----"
        /bin/cat "$mine"
        say "---------------------"
    fi
    printf 'Did a notification from the factory account reach you in THIS session for request %s? yes or no: ' "$i"
    IFS= read -r saw || saw=""
    say "Signing it with the test key. APPROVE 1Password's prompt."
    say "+ SSH_AUTH_SOCK=<1Password agent> /usr/bin/ssh-keygen -Y sign -q -f $PUB -n $NAMESPACE $mine"
    if [ "$DRY" -eq 0 ]; then
        SSH_AUTH_SOCK="$AGENT_SOCKET" /usr/bin/ssh-keygen -Y sign -q -f "$PUB" -n "$NAMESPACE" "$mine" || stop "no signature for request $i"
        printf 'request %s: notification seen here: %s; %s seconds from showing to signed\n' "$i" "$saw" "$(( $(/bin/date +%s) - began ))" >> "$SEEN"
    fi
    i=$((i + 1))
done
say "Done. The factory's account now runs its own tests in the background for about 20 minutes. Nothing to do."
