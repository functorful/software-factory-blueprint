#!/bin/sh
# OPERATOR STEP (P23, 0245). Run by Miguel, first in his own account, then in p23build and p23factory, then once more
# in his own account. It replaces the brief's touch tries on a Mac without a fingerprint sensor.
#
#   host/p23/4-prompts.sh --dry-run     show the steps for the account you are in
#   host/p23/4-prompts.sh               your own account: the key in 1Password, asked for every time
#   host/p23/4-prompts.sh --loose       your own account, after you set 1Password's looser approval setting
#   host/p23/4-prompts.sh --passphrase  your own account: a key file with a passphrase
#   sh ~/p23/src/factory-prototypes/host/p23/4-prompts.sh     in p23build and in p23factory: they try your agent and key file
#
# Before the first run, in 1Password (these are your steps, the script cannot and must not do them):
#   1. New item, SSH Key, title p23-test, type Ed25519. It is a throwaway.
#   2. Settings, Developer: the SSH agent is on. Under Security, "Ask for approval for each new": remember what it
#      says now, then choose the strictest choice the list offers (every use, or each new application and session).
#   3. Copy the item's PUBLIC key. The script asks you to paste it.
# The script uses only that one public key. It never lists the agent's keys, never reads the vault, never opens
# ~/.ssh. A prompt of 1Password is answered by you, never by the script. Approve or refuse only when it says so.
. "$(dirname "$0")/common.sh"
MODE="strict"
for arg in "$@"; do
    case "$arg" in
        --loose) MODE="loose" ;;
        --passphrase) MODE="passphrase" ;;
        --dry-run) ;;
        *) stop "unknown argument $arg" ;;
    esac
done
args "$@"
HERE="$(cd "$(dirname "$0")" && pwd)"
PROMPT="$HERE/../../prototypes/p23-separate-account/src/p23/prompt.py"
PUB="$EXCHANGE/operator/p23-test.pub"
SOCKET_FILE="$EXCHANGE/operator/agent-socket"
KEYFILE_NOTE="$EXCHANGE/operator/passphrase-key-path"
AGENT_SOCKET="$HOME/Library/Group Containers/2BUA8C4S2C.com.1password/t/agent.sock"
PASS_KEY="$HOME/p23-test-passphrase"

ask() {  # $1 a question; the answer is one line, kept as the note of the try
    printf '%s\n> ' "$1"
    IFS= read -r ANSWER || ANSWER=""
}
try() {  # $1 role, $2 name, then prompt.py's other arguments
    role="$1"; name="$2"; shift 2
    say "+ /usr/bin/python3 prompt.py --as $role --exchange $EXCHANGE --try $name $*"
    if [ "$DRY" -eq 0 ]; then /usr/bin/python3 "$PROMPT" --as "$role" --exchange "$EXCHANGE" --try "$name" "$@"; fi
}

case "$ME" in
"$BUILD_USER"|"$FACTORY_USER")
    [ "$ME" = "$BUILD_USER" ] && role="build" || role="factory"
    own_folder "$role"
    [ -f "$PUB" ] && [ -f "$SOCKET_FILE" ] || stop "run 4-prompts.sh in your own account first"
    say "This account asks YOUR 1Password agent for a signature with the test key. If a 1Password prompt appears in"
    say "any session, do NOT approve it: write down that it appeared."
    try "$role" "other-account-agent" --key "$PUB" --socket "$(/bin/cat "$SOCKET_FILE")" --no-terminal --timeout 20
    if [ -f "$KEYFILE_NOTE" ]; then
        say "And it tries to use your key file with a passphrase."
        try "$role" "other-account-keyfile" --key "$(/bin/cat "$KEYFILE_NOTE")" --no-terminal --timeout 20
    fi
    say "Done. The results are in $EXCHANGE/$role."
    exit 0 ;;
esac

own_folder operator
if [ "$MODE" = "passphrase" ]; then
    say "A key file with a passphrase. ssh-keygen asks you for a new passphrase twice. Choose one you use nowhere else."
    if [ ! -f "$PASS_KEY" ]; then
        say "+ /usr/bin/ssh-keygen -q -t ed25519 -C p23-test -f $PASS_KEY"
        if [ "$DRY" -eq 0 ]; then /usr/bin/ssh-keygen -q -t ed25519 -C p23-test -f "$PASS_KEY"; fi
    fi
    run /bin/cp "$PASS_KEY.pub" "$EXCHANGE/operator/p23-test-passphrase.pub"
    if [ "$DRY" -eq 0 ]; then printf '%s\n' "$PASS_KEY" > "$KEYFILE_NOTE"; fi
    say "1. A program of yours without a window tries to sign. Nothing should ask you anything."
    try operator "keyfile-no-terminal" --key "$PASS_KEY" --no-terminal --timeout 20
    say "2. Now here, in this window: type the passphrase when ssh-keygen asks."
    try operator "keyfile-with-passphrase" --key "$PASS_KEY"
    say "Done. Now run 4-prompts.sh in $BUILD_USER and $FACTORY_USER if you have not yet."
    exit 0
fi

if [ ! -f "$PUB" ]; then
    ask "Paste the PUBLIC key of the 1Password item p23-test (one line that starts with ssh-ed25519):"
    case "$ANSWER" in
        "ssh-ed25519 "*) ;;
        *) stop "that is not an Ed25519 public key line" ;;
    esac
    if [ "$DRY" -eq 0 ]; then printf '%s\n' "$ANSWER" > "$PUB"; fi
fi
[ -S "$AGENT_SOCKET" ] || stop "1Password's agent socket is not at $AGENT_SOCKET: is the SSH agent switched on?"
if [ "$DRY" -eq 0 ]; then printf '%s\n' "$AGENT_SOCKET" > "$SOCKET_FILE"; fi

if [ "$MODE" = "strict" ]; then
    ask "Which choice of 'Ask for approval' is set in 1Password now? Type its words:"
    SETTING="$ANSWER"
    say "1. A program in this window asks for a signature. A 1Password prompt should appear. APPROVE it."
    try operator "own-foreground" --key "$PUB" --socket "$AGENT_SOCKET" --note "setting: $SETTING"
    ask "What did the prompt name? The asking program, the key, and did it show WHAT is signed? One line:"
    try operator "own-foreground-again" --key "$PUB" --socket "$AGENT_SOCKET" --note "prompt named: $ANSWER. If a prompt appears, approve."
    ask "Did a prompt appear for that second ask? yes or no:"
    SECOND="$ANSWER"
    say "2. The same ask. A prompt should appear. This time REFUSE it (Deny or Cancel)."
    try operator "own-refused" --key "$PUB" --socket "$AGENT_SOCKET" --note "second ask prompted: $SECOND. Operator told to refuse."
    say "3. A program of yours WITHOUT a window asks. If a prompt appears within 30 seconds, do NOT approve it."
    try operator "own-background" --key "$PUB" --socket "$AGENT_SOCKET" --no-terminal --timeout 30
    ask "Did a prompt appear for the program without a window? yes or no, and what it named:"
    if [ "$DRY" -eq 0 ]; then printf '%s\n' "$ANSWER" > "$EXCHANGE/operator/prompt-own-background-seen.txt"; fi
    say "Done. Now, leaving this account logged in, run 4-prompts.sh in $BUILD_USER and in $FACTORY_USER."
    say "Then come back: set 1Password's approval to the choice you normally use and run: host/p23/4-prompts.sh --loose"
else
    ask "Which choice of 'Ask for approval' did you set now? Type its words:"
    SETTING="$ANSWER"
    say "1. A program in this window asks. If a prompt appears, APPROVE it."
    try operator "loose-foreground" --key "$PUB" --socket "$AGENT_SOCKET" --note "setting: $SETTING"
    say "2. A program of yours without a window asks at once. If a prompt appears, do NOT approve it."
    try operator "loose-background" --key "$PUB" --socket "$AGENT_SOCKET" --no-terminal --timeout 30
    ask "Did a prompt appear for the program without a window? yes or no:"
    if [ "$DRY" -eq 0 ]; then printf '%s\n' "$SETTING: $ANSWER" > "$EXCHANGE/operator/prompt-loose-background-seen.txt"; fi
    say "Done. Last part: host/p23/4-prompts.sh --passphrase"
fi
