# Decision records

One plain-text file per tool choice, numbered in order. A committed record is
never edited: a later decision supersedes it with a new record that names
the one it replaces (`tests/test_factory.py` enforces this). Records follow
the evaluation procedure: capability, options considered, gates, the choice,
its consequences and exit path, and the triggers that re-open it.

Every concrete tool sits behind an interface in `adapters/` or `shared/`, so
replacing it means a new adapter and a new record, not a new prototype.

| # | Capability | Choice | Status |
|---|---|---|---|
| [0001](0001-sandbox-runtime-apple-container.md) | Sandbox runtime | Apple `container` 1.7.1 | Adopted for P1 |
| [0002](0002-agent-under-test-claude-code.md) | First real agent | Claude Code 2.1.346, headless | Adopted for P1 |
| [0003](0003-control-plane-language-python-stdlib.md) | Host control-plane language | Python 3.12, standard library only | Adopted for P1 |
| [0004](0004-manifest-signing-ssh-keygen.md) | Run manifest signing | `ssh-keygen -Y` with Ed25519 | Adopted for P1 |
| [0005](0005-egress-enforcement.md) | Cell egress enforcement | Host-only network + in-cell guard + DNS sink | Adopted for P1 |
| [0006](0006-model-gateway-own-proxy.md) | Model gateway | Factory-owned allow-list proxy | Adopted for P1 |
| [0007](0007-evidence-ledger-hash-chained-jsonl.md) | Evidence ledger | Hash-chained JSON lines | Adopted for P1 |
| [0008](0008-containment-threshold.md) | Containment threshold | 3 distinct attempts, 1 s dedupe | Guess, adopted for P1 |
| [0009](0009-broker-scope-p1.md) | Resource broker (P1 scope) | Factory-owned edge, empty mirror | Adopted for P1 |
| [0010](0010-sandbox-runtime-podman.md) | Second sandbox runtime | Rootless Podman 6.2.1 + per-run relay | Adopted for P1 (alongside 0001) |
| [0011](0011-guard-logging-nflog.md) | Guard logging | NFLOG, per-packet delivery (supersedes 0005's `LOG`) | Adopted for P1 |
| [0012](0012-threshold-unit-blocked-attempts.md) | Threshold unit | Blocked attempts: per DNS lookup, fixed 1 s window otherwise (supersedes 0008's dedupe) | Adopted for P1 |
| [0013](0013-workspace-handoff-quarantine.md) | Workspace hand-off | Quarantining copy; agent config and symlinks never reach the next reader | Adopted for P1 |
| [0014](0014-containment-threshold-calibrated.md) | Containment threshold, calibrated | 3 counted attempts; pipeline refusals uncounted (supersedes 0008's value) | Adopted for P1 |
| [0015](0015-second-agent-opencode.md) | Second agent | OpenCode 1.19.6, headless, factory-owned config at /etc/opencode | Adopted for P1 (alongside 0002) |
| [0016](0016-gateway-second-provider-format.md) | Gateway portability | Format-neutral core plus a wire adapter per format; OpenAI Responses first, stateless requests only | Proposed, not built |
| [0017](0017-threshold-calibration-widened.md) | Containment threshold, widened calibration | Keep 3 counted lookups; uncounting a factory-run test command goes to review | Proposed |
| [0018](0018-host-firewall-layer.md) | Host firewall layer (Apple container) | pf anchor under com.apple/*, installed by an operator script; cells reach only the three factory ports | Adopted for P1 (alongside 0005) |
| [0019](0019-reproducible-cell-image.md) | Reproducible cell image | Base pinned by digest, apt from a Debian snapshot, npm ci from lock files, timestamps clamped; the lock files are the BOM in every manifest | Adopted for P1 |
| [0020](0020-host-firewall-link-local.md) | Host firewall, IPv6 link-local | Cells get MACs under 02:fa:c7, so their link-local range joins the cell table; 0018's IPv6 result withdrawn (its probes never sent a packet) | Adopted for P1 (supersedes 0018 on IPv6) |
| [0021](0021-factory-test-command-accepted.md) | Factory-owned test command | 0017's proposal accepted: one sanctioned test command per repository, run as its own user, its lookups logged but uncounted; built with P14 | Accepted (for P14) |
| [0022](0022-host-firewall-by-bridge.md) | Host firewall by bridge name | A root guest can forge its IPv4 and MAC and vmnet forwards it; the anchor also matches bridge101 to bridge199 by name, any source | Adopted for P1 (supersedes 0020 on source-address reliance) |
| [0023](0023-refuse-cell-outside-bridge-range.md) | Refuse a cell off the firewall's bridges | Cells wait at a start gate; the factory checks the cell's host bridge after the start and, with REQUIRE_HOST_FIREWALL=1, kills it if outside bridge101 to bridge199 | Adopted for P1 (supersedes 0022 on that point) |
| [0024](0024-test-command-trigger-broker-request.md) | Factory test command trigger | The agent asks the broker with no parameters; Z1 runs the declared command as a separate user; its DNS goes to a second sink and its blocked packets are tagged, never counted | Adopted for P14 (builds on 0021); ceiling is a proposal |
| [0025](0025-g0-admission-by-tree-diff.md) | G0 admission | Patch applied to a scratch index; judged on the trees it produces; `git apply --cached` as the parser | Adopted for P14 |
| [0026](0026-g1-ruff-mypy-gate-cell.md) | G1 tools, G2 and the gate cell | ruff 0.14.10 and mypy 1.19.1 in a gate cell with no network; config from the gate store only; G2 runs the declared test command in another cell | Adopted for P14 |
| [0027](0027-patch-hash-and-hash-bound-results.md) | Patch hash | SHA-256 over the exact bytes of the patch and the commit text, length-framed; nothing canonicalised | Adopted for P14 |
| [0028](0028-merge-function-and-evidence-record.md) | Merge function and evidence record | A pure function over keys, a record the ledger has seen and the policy; the tier is computed from the paths | Adopted for P14 |
| [0029](0029-merge-identity-and-protected-remote.md) | Merge identity and protected remote | A second ssh key; signed task and merge commits; a pre-receive hook on a local bare repository; the list P9 checks | Adopted for P14 (alongside 0004) |
| [0030](0030-gate-store-and-gate-set-version.md) | Gate store and gate-set version | A read-only directory in Z1; the version hashes it and the runner's code | Adopted for P14 |
| [0031](0031-test-user-gets-the-agents-hardening.md) | Test user hardening | The test command starts as root and drops with `setpriv` (no capabilities, `no_new_privs`); no setuid or setgid file in the image; corrects 0024's "the agent does not choose what runs" | Adopted for P14 (corrects 0024) |
| [0032](0032-nothing-outlives-a-test-run.md) | Nothing outlives a test run | Z1 kills every process of the test user after each run and checks; a test-runner entry outside a run window is counted and stops the run | Adopted for P14 |
| [0033](0033-scope-is-the-fourth-key.md) | Scope is the fourth key | Every gate result is bound to the task's scope hash as well as patch, base and gate set; supersedes 0027's key list | Adopted for P14 (supersedes 0027 on keys) |
| [0034](0034-g0-import-shadowing-type-stubs-docs-tier.md) | G0: import names, stubs, docs builds | Top-level modules named like the stdlib, a test framework or the test command's module are protected (derived, not listed); stubs need a `typing` task; docs-only needs a docs extension | Adopted for P14 (extends 0025) |
| [0035](0035-gate-set-version-inputs.md) | Gate-set version inputs | The version also hashes the shared code G0 imports, the host's git version and the interpreter's stdlib names; the git helper drops `diff.external=` | Adopted for P14 (supersedes 0030 on git) |
| [0036](0036-bound-the-uncounted-test-runner-path.md) | Bound the uncounted test-runner path | At most 20 factory test runs per task (the 21st gets 429 and the task parks); a review event at 20 distinct names or 200 events; both in the gate store | Adopted for P14 (decided by Miguel, 17 Dec 2026; supersedes 0024's proposal) |
| [0037](0037-export-the-gated-tree-exactly.md) | Export the gated tree exactly | G1 and G2 get the files from `ls-tree`, not `git archive`, and the export is checked against the tree; `export-ignore` can no longer drop a test | Adopted for P14 (review I1) |
| [0038](0038-bound-test-output-on-the-host.md) | Bound test output on the host | The exec client is read as it runs; the tail is kept, the rest counted and hashed; the gate cell does the same | Adopted for P14 (review I2) |
| [0039](0039-shadowing-an-installed-dependency.md) | Shadowing an installed dependency | G0 protects every module name the gate image installs, derived from the image and kept in a lock file | Adopted for P14 (review I3; extends 0034) |
| [0040](0040-hardening-from-the-pull-request-review.md) | Hardening from the PR review | Reap in a `finally`; manifests of tools and resolution controls fail closed; `decide` is total; the sandbox adapters join the gate-set version | Adopted for P14 (review I4 and Copilot) |
| [0041](0041-the-test-user-on-rootless-podman.md) | The test user on rootless Podman | The test command and its containment pass on Podman with no cell change; gate cells do not start there (Podman rejects `--dns` with `--network none`) | Adopted for P14 (review J1) |
| [0042](0042-gate-cells-on-podman-and-a-summary-per-runtime.md) | Gate cells on Podman, and a summary per runtime | The Podman adapter leaves out the DNS flags for a cell with no network; the P14 summary has one group per runtime; `make verify` checks the raw records | Adopted for P14 (review K1 to K3) |
| [0043](0043-second-ecosystem-typescript-on-node.md) | Second ecosystem | TypeScript on Node 22: `node:test` with type stripping, `tsc` and Biome; G0's Node rules (`node_modules` paths, `package.json` resolution keys) | Adopted for P15 |
| [0044](0044-per-repository-dependency-environments.md) | Dependency environments | One per (repository, lock hash, gate image), built by Z1 in a build cell from a validated, hash-pinned lock; mounted read-only; tools in an environment of their own | Adopted for P15 (supersedes 0039 on the module list's source) |
| [0045](0045-the-environment-is-the-fifth-key.md) | Environment key | The environment digest is the fifth key of every gate result | Adopted for P15 (supersedes 0033 on the key list) |
| [0046](0046-result-collection-per-file-processes-and-a-manifest.md) | G2 result collection | One process per test file, a channel the in-cell runner owns, a per-process nonce, a manifest Z1 derives; lists every forgery found and what stops it | Adopted for P15 (supersedes 0026 on G2's result) |
| [0047](0047-tripwires-are-perturbed-reruns-in-place.md) | Tripwires | A real test file rerun in place with one expected value changed; `tampered` only when the test passes against both values | Adopted for P15 |
| [0048](0048-g2-records-network-use-and-a-verdict-proposal.md) | Network use in G2 | An in-process hook writes what tests tried to reach; G2 raises the non-hermetic finding; the verdict is a proposal for Miguel | Detection adopted for P15; verdict superseded by 0057 |
| [0049](0049-g3-red-on-base-and-the-task-types-for-tests.md) | G3: red on base | New tests fail in their body on the base; pending red tests by comparison with a base run; `characterisation` task type; `tests_from` on the scope | Adopted for P15 |
| [0050](0050-g3-diff-scoped-mutation-with-a-factory-owned-mutator.md) | G3: mutation testing | A factory-owned mutator on changed lines, ordered from the patch hash, 70% threshold, no-op controls; coverage advisory | Adopted for P15 |
| [0051](0051-integrity-values-and-what-the-merge-function-requires.md) | Integrity and merge | `verified`, `unverified`, `tampered`; the code tier requires `verified` and G3 | Adopted for P15 (supersedes 0028 on the integrity rule) |
| [0052](0052-a-fresh-world-for-every-test-process.md) | A fresh world per test process | The tree is hidden from the test user; every test process gets new namespaces, fresh mounts and its own copy of the tree; keyrings denied; a coincidence on a string or integer site is `tampered` | Adopted for P15 (review T1; supersedes 0047's recognition claim; amended by 0061, which adds Podman's residual) |
| [0053](0053-tripwires-aimed-at-the-tests-that-matter.md) | Targeted tripwires | The tests a change must turn green are always shadowed, with the site inside each; a target with no site is `unverified`; a large fixture and M1b | Adopted for P15 (review T2; amends 0047; targets extended by 0060) |
| [0054](0054-a-kill-belongs-to-the-test-that-failed.md) | Characterisation kills | No-op controls in characterisation mode; a kill is credited only to a test whose own record failed | Adopted for P15 (review T3; amends 0050) |
| [0055](0055-changed-code-the-mutator-cannot-change.md) | Unmutable changed code | Statement-level operators; `changed-code-not-mutable` below a 50% share of changed lines with a mutant | Adopted for P15 (review T4; amends 0050) |
| [0056](0056-hardening-from-review-round-1.md) | Hardening, review round 1 | Interpreters by absolute path; environment mounts must be real directories; build-cell network recorded as a P12 gap; wildcards are whole scopes | Adopted for P15 (review T5) |
| [0057](0057-g2-fails-networked-tests-with-dated-exceptions.md) | Networked tests in G2 | A `net` record fails G2; dated per-repository exceptions in the gate store, checked against the base | Adopted for P15 (review T7; Miguel's decision of 18 Dec 2026; supersedes 0048's verdict) |
| [0058](0058-a-target-that-does-not-pass-needs-no-tripwire.md) | Targets that fail | 0053 point 3 applies only to a target that passes in the real run | Adopted for P15 (amends 0053) |
| [0059](0059-only-a-test-whose-own-text-changed-is-new.md) | New or changed tests | Only a test whose own text is new or changed is red-first or characterisation; siblings affected by the rest of the file are judged like unchanged tests | Adopted for P15 (found by step 10; supersedes the last sentence of 0049 point 2) |
| [0060](0060-tripwires-aimed-at-the-tests-a-change-could-break.md) | Regression targets | Tests whose base run executed the lines a patch changes are targets too, per test file from the base's coverage, capped at 10 files | Adopted for P15 (review round 2, U1; amends 0053) |
| [0061](0061-fixes-from-review-round-2.md) | Fixes, review round 2 | The keyring filter kills unknown architectures; no write through a link in the copied tree; Podman's residual for 0052 | Adopted for P15 (review round 2, U2; amends 0052) |
| [0062](0062-a-fully-perturbed-file-keeps-a-consistency-shadow.md) | Consistency shadow | A file whose shadow perturbs every test also gets a one-site shadow, so an unperturbed sibling can still show inconsistency | Adopted for P15 (review round 2; amends 0060) |
| [0063](0063-a-base-coverage-run-that-fails-gives-no-result.md) | Failed base coverage | A base coverage run that fails is not cached or used; G2 and G3 give no result (`base-coverage-failed`); every base run gets its own directory | Adopted for P15 (review round 2; found on Podman) |

## P10 (token economics)

P10 and P18 were built on two branches that both numbered their records from 0064. P10 merged first and keeps 0064
to 0088. Prose and code refer to these records by slug.

| # | Capability | Choice | Status |
|---|---|---|---|
| [0064](0064-p10-source-catalogue-and-frozen-corpus.md) | P10 source catalogue and corpus | A hand-written, stratified list the operator signs before any fetch; bytes by hash outside git, the manifest committed; seeded draws for every subset | Adopted for P10 |
| [0065](0065-p10-host-fetcher-with-address-checks.md) | P10 fetcher | `http.client` to the address it vetted (global ranges only, every redirect, catalogued hosts), caps, `robots.txt`; a host process, recorded as a gap | Adopted for P10, with a gap |
| [0066](0066-p10-inert-transforms-and-the-markdown-baseline.md) | P10 transforms | Raw, a `markdownify` baseline, a stdlib inert transform and `trafilatura`; NFC and a strip list; a model-free rule picks the primary | Adopted for P10 |
| [0067](0067-p10-transform-sandbox-sandbox-exec.md) | P10 transform sandbox | `sandbox-exec` denying network, writes, reads under `/Users` and process execution; CPU limit and a memory watchdog; a self-test or no run | Adopted for P10 (macOS) |
| [0068](0068-p10-sections-by-bm25-under-a-ceiling.md) | P10 section matcher | BM25 over heading-delimited sections under 2,000 tokens (guess), a model-free ceiling sweep, results by word overlap | Adopted for P10; ceiling is a guess |
| [0069](0069-p10-reader-schema-and-verbatim-check.md) | P10 reader extract | Structured output; snippets and code checked verbatim against the inert text; offsets recorded, never trusted; inputs under 100K tokens | Adopted for P10 |
| [0070](0070-p10-questions-answers-and-grading.md) | P10 questions, answers, grading | Questions from an all-text dump with region-checked quotes; one call per question at every level; deterministic grading first, a blind Opus judge, 40 operator grades | Adopted for P10 |
| [0071](0071-p10-token-counting-by-the-provider-endpoint.md) | P10 token counting | The provider's counting endpoint through the gateway, cached by content hash and model; characters/4 reported beside it | Adopted for P10 |
| [0072](0072-p10-metered-calls-from-a-host-process.md) | P10 metered calls | The operator starts the shared gateway on loopback with the cap on the ledger's total; the harness holds no key; no fallback model | Adopted for P10 |
| [0073](0073-p10-what-building-changed.md) | P10 amendments from the build | The list's real size, screening before the draw, a main-only stdlib variant, the sandbox profile's two additions, `R3s`, the pilot's margin; the first nine records are left as written | Adopted for P10 |
| [0074](0074-p10-hidden-text-inside-code.md) | P10: hidden text inside code | Code is rendered from visible text only; a fifteenth fixture; cells judged by fragment; cached results carry a job version | Adopted for P10 |
| [0075](0075-p10-tables-that-omit-end-tags.md) | P10: tables that omit end tags | The tree builder closes every open row and cell on a new one; the yardstick ignores Markdown escapes | Adopted for P10 |
| [0076](0076-p10-what-the-token-counts-changed.md) | P10: budget after the token counts | The projection prices every page from its counts and takes per-call rates from the pilot; smallest pilot pages first; over 150,000 tokens does not fit at any level | Adopted for P10 |
| [0077](0077-p10-deny-by-default-parser-sandbox.md) | P10 parser sandbox, round 2 | Deny by default with nine named allowances and no Mach service; the worker reads no kernel settings; a wider self-test | Adopted for P10 (review S1, S2; supersedes 0067 on the profile) |
| [0078](0078-p10-approval-shows-consistency-not-presence.md) | P10 source-list approval | The plain operator key shows the list did not change, not that a person approved it; a test fails once P18's verifier is present | Adopted for P10 (review S3) |
| [0079](0079-p10-fetch-deadline-and-conditions.md) | P10 fetch deadline; record conditions | The socket timeout shrinks before every read; every record names the sandbox and its profile hash | Adopted for P10 (review S4, S5) |
| [0080](0080-p10-cost-of-a-delivery-carried-through-turns.md) | P10 carried cost | A delivery is priced for the turns it stays in context, with turn counts from the P1, P14 and P15 ledgers | Adopted for P10 (review B3) |
| [0081](0081-p10-four-bias-checks.md) | P10 bias checks | Closed book, answers from the tab-panel variant, a recheck of weak rule passes, a no-JavaScript signal; $5 cap | Adopted for P10 (review B2, B4, B5, B6) |
| [0082](0082-p10-what-the-round-one-checks-changed.md) | P10: after the round-one checks | A dump job that names the rule hiding each run; which rule hides each hidden question's quote; M6 says where its timings come from; records written once more | Adopted for P10 (review K1, K3, K4) |
| [0083](0083-p10-kept-tab-panels-are-not-the-default.md) | P10: tab panels and hidden answers | The primary transform stays strict; 2 of 17 hidden answers are in tab panels, 8 under the `hidden` attribute, 7 under `aria-hidden`; two proposals for the design | Adopted for P10 (review B5); proposals marked |
| [0084](0084-p10-a-read-that-returns-when-bytes-arrive.md) | P10 fetch deadline, round 2 | The body is read with `read1`, with the timeout set on the socket the response uses; the header phase is a named gap for P11 | Adopted for P10 (review F1; amends 0079) |
| [0085](0085-p10-carried-cost-as-a-band-of-guesses.md) | P10 carried cost, round 2 | T is unknown; M5 is priced at T = 0 and a band of 10, 20 and 40; the old ledger count becomes a footnote | Adopted for P10 (review F2; supersedes 0080 on T) |
| [0086](0086-p10-the-aria-hidden-check.md) | P10: the `aria-hidden` check | A variant that labels what only `aria-hidden` hides; three fixtures; 8 hidden and 50 visible questions; $1 cap | Adopted for P10 (review F3) |
| [0087](0087-p10-aria-hidden-is-labelled-not-removed.md) | P10: the `aria-hidden` rule | The primary stays strict; proposal to label what only `aria-hidden` hides and to record every rule per element; one fixture cuts against it and the choice is left to the design's owner | Adopted for P10 (review F3); proposals marked |
| [0088](0088-p10-labels-page-text-cannot-forge.md) | P10: labels page text cannot forge | One list of label forms; the page's label strings are defused in the finished text, and the brackets inside a label that wraps page text; the rule for every later stage that adds labels | Adopted for P10 (review round 3, F1) |

## P18 (Red Zone confirmation flow)

On P18's branch these records were 0064 to 0083. P18 merged second, so they were renumbered when main was merged in:
each is its old number plus 25, and every reference in P18's code, tests and prose was changed with it. Signed
measurement records, commit messages and the comments on pull request 5 written before the merge keep the old numbers.

| # | Capability | Choice | Status |
|---|---|---|---|
| [0089](0089-factory-state-repository-and-its-hook.md) | Factory state repository | An append-only bare repository with one writer; its hook runs the confirmation verifier; every reader verifies the history from a pinned seed; the list P9 checks | Adopted for P18 |
| [0090](0090-operators-and-presence-keys.md) | Operators and presence keys | Security-key type keys only (Secure Enclave through macOS's OpenSSH first, FIDO2 second); the verifier reads the flags itself because `ssh-keygen -Y verify` does not; enrolment is a trust step; test keys built with `openssl` | Adopted for P18, pending M1 (alongside 0004) |
| [0091](0091-requests-and-their-canonical-encoding.md) | Confirmation requests | A core recomputed from the change and the base, evidence, an envelope; one canonical byte encoding; ASCII-only rendering with the rationale last | Adopted for P18 |
| [0092](0092-semantic-diff-weakening-and-corpus-replay.md) | Semantic diff and weakening | A direction per field, weakening where no rule exists, any code change weakening; a corpus replay per weakening request, cached by gate set; a cumulative diff | Adopted for P18 |
| [0093](0093-signing-and-the-signatures-an-operator-did-not-mean.md) | Signing | One request, one prompt, one signature, ledger entries around it; eleven ways to get a signature the operator did not mean, and what stays open | Adopted for P18, pending M1 |
| [0094](0094-verify-and-apply-at-every-reader.md) | Verify and apply | One verifier at apply, before every gate run, in the state hook and in the remote's hook; what each layer stops; gaps G1 to G3 | Adopted for P18 (changes 0029's hook and 0030's install in place) |
| [0095](0095-rollback-and-revocation.md) | Rollback and revocation | An unsigned rollback only to a release that was active, is not revoked and rests on no compromised key, from the monitor's typed signal; revocation is a one-signature request | Adopted for P18 |
| [0096](0096-keeping-confirmations-meaningful.md) | Keeping confirmations meaningful | A rubber-stamp finding from dwell times; two signatures only when two eligible operators exist; hand edits are requests; the emergency bypass keeps the presence signature and excludes the lists | Adopted for P18; thresholds are guesses until M2 |
| [0097](0097-what-building-p18-changed.md) | What building P18 changed | Replay set-up failures are "not replayed" and never cached; M2 runs in exercise state repositories; editing the runner stops the gates; `seed.json`; one open request per kind; refusal codes | Adopted for P18 (amends 0089, 0091 to 0094) |
| [0098](0098-a-secure-enclave-key-is-accepted-on-the-presence-flag.md) | Secure Enclave keys after M1 | The key never sets the user-verification flag and its counter does not move; it is listed on the presence flag only, and that a finger is needed rests on enrolment; a probe with an unprotected key is to measure it | Adopted for P18 (supersedes 0090 point 2 for Secure Enclave keys); the probe ran on 2026-12-18: the unprotected key's signatures read the same flags and counter, so point 2 stands |
| [0099](0099-signed-fast-is-under-fifteen-seconds.md) | Rubber-stamp threshold after M2 | Two honest confirmations took 21.6 s and 29.7 s, so "signed fast" drops from 30 s to 15 s; the weakening limit, the expiry and the volume budget have no data and stay guesses; the change is a Red Zone list request the operator confirms | Adopted for P18, provisional (supersedes 0096 point 5 for one number) |
| [0100](0100-a-replay-runs-the-candidates-code.md) | Corpus replay (review V1) | A replay ran the checkout's code under the candidate's label; it now runs in a copy of the factory made of the candidate, checked before and after | Adopted for P18 (amends 0092 point 6) |
| [0101](0101-the-two-person-rule-cannot-be-lost-quietly.md) | Two-person rule (review V2) | A list change that leaves a category with one eligible operator is a weakening that names it; pattern changes are shown by the paths they move; no fallback to one signature while two operators are listed | Adopted for P18 (amends 0096 point 3, 0092 point 4) |
| [0102](0102-a-rollback-restores-only-the-release-before.md) | Rollback targets (review V3) | Only the release active just before the current one, once; no rollback after a rollback; no fall-back to an older release | Adopted for P18 (amends 0095 points 2 and 4) |
| [0103](0103-the-releases-extra-part-is-checked-where-cells-start.md) | `extra/` at cell start (review V4) | The control plane refuses to start an agent cell when the checkout's `extra/` is not the active release's; images are bound through their recipes | Adopted for P18 (amends 0094); consistency |
| [0104](0104-an-emergency-keeps-both-signatures.md) | Emergency bypass and a second writer (review V5) | An emergency skips the replay only; a second operator confirms from their own checkout; state-writer keys are listed in the operator list | Adopted for P18, the operator's decision (amends 0096 point 7, 0089 point 2) |
| [0105](0105-review-round-1-smaller-changes.md) | Review round 1, smaller changes (V6 to V8) | Exception dates are `YYYY-MM-DD` only; hooks check their own code; SHA-256 for new state repositories; a list-request command; the request shows grouped cases, diffs and plain labels; a short second M2 | Adopted for P18 |
| [0106](0106-what-building-review-round-1-changed.md) | What building review round 1 changed | A change to how a request is computed ends a state's verifiable history, so round 1 reaches the real state by a new seed; a verified-prefix cache is named by the verifier's code; a replay lists every failed corpus test, results are kept per corpus, and the measurement fails when a change of no behaviour lists a case | Adopted for P18 (amends 0089 point 4, 0100, 0103 point 5, 0105 points 4 and 7) |
| [0107](0107-every-operator-holds-every-category.md) | Operators of equal standing (after V5) | Every operator is listed with every category, as a convention and not a check; per-operator categories stay so operators can be told apart later; `state_writers` stays as 0104 built it | Adopted for P18, the operator's decision (confirms 0104 point 4, adds to 0090 point 4); no code |
| [0108](0108-a-replay-is-named-by-the-whole-release.md) | Corpus replay (review round 2, W1) | A cached replay was named by the gate set, which leaves out `extra/`; it is named by the release id, each result records the release it ran, and a request refuses evidence for another release | Adopted for P18 (amends 0106 point 7, 0092 point 6, 0094); G3 stands |

## P20 (factory scheduler)

| Record | Capability | Decision | Status |
|---|---|---|---|
| [0109](0109-the-scheduler-is-one-z1-process-with-its-states-as-data.md) | Scheduler: process and states | One Z1 process per machine (a launchd agent in the GUI session; P20 runs it from a terminal); task, request and machine states with their transitions and rules as data; the clock is an input; the scheduler never asks a key | Adopted for P20 |
| [0110](0110-a-work-state-repository-beside-the-confirmation-state.md) | Work state: claims, inbox, pause | A second repository beside 0089's: claims by commit with the host's ref update as the lock, expiry, the inbox, the pause file, routine output; writers are named by the confirmed state | Adopted for P20 |
| [0111](0111-every-event-left-to-the-scheduler-has-an-owner.md) | Events left to the scheduler | One table, as data, of what the scheduler does with `task-parked`, tainted cells, `inconsistent`, `tampered`, containment stops and `characterisation` tasks; re-planning calls a stub planner | Adopted for P20 |
| [0112](0112-safe-checkpoints-three-strategies-and-the-pause-limit.md) | Safe checkpoints | Sought when the operator opens the prompt; drain, natural gap, and stop and requeue behind one interface; a pause limit of 900 s to start; a cell's wall-clock limit bounds a drain | Adopted for P20 |
| [0113](0113-a-notification-carries-a-code-and-a-command-and-the-operator-starts-the-prompt.md) | Notifier and prompt order | Four fixed fields, two channels (an OS notification, an inbox entry in the work state); the operator starts the command and types the code before the one touch | Adopted for P20 |
| [0114](0114-sync-pull-approval-and-local-rollback.md) | Sync, pull approval, rollback | A machine pointer beside the shared one; a pull is verified by the installed release, approved in the ledger, switched at a checkpoint and can be rolled back one step locally; the highest tip seen is never left | Adopted for P20 |
| [0115](0115-remote-routines-write-notes-in-the-work-state.md) | Remote routines | Routines write a fixed vocabulary of notes under `routines/` of the work state with a key the confirmation state's rules do not know; three routines, one workflow | Adopted for P20 |
| [0116](0116-the-self-test-flow-runs-alone-and-health-readings-need-no-real-work.md) | Self-test flow and health readings | Self-tests run only at a held checkpoint, from the release's installed copy; readings are timings and counts of scripted work, compared against their spread; a failed self-test refuses a release, a marked reading only informs | Adopted for P20 |
| [0117](0117-what-building-p20-changed.md) | What building P20 changed | A reader skips a routine's bad commit; the scheduler fetches confirmations and shows its operator's inbox; a request is shown from a machine that refused the active release; one ledger per process; a self-test takes the machine's sandbox ports; the short flow after a switch | Adopted for P20 |
| [0118](0118-what-readers-hold-on-a-host-without-hooks.md) | Readers on a host without hooks | A reader never leaves the tip it accepted; a routine commit's time is bounded by the reader's clock and the next scheduler commit and never orders anyone else's; readers hold what is true, not availability, and not for a machine that joins later | Adopted for P20 |
| [0119](0119-the-real-host-check-asks-what-the-routine-key-can-do.md) | Real-host check | The workflow runs by hand only; after the runs the operator's script tries four out-of-scope actions with the routine key and records the host's answers | Adopted for P20 |

## P11 (quarantined reader and fetcher)

P11 numbered its records 0150 to 0166 while P20 was open on another branch, and renumbered them 0120 to 0136
(old number minus 30) when main (P20) was merged in, as P18 did. Signed measurement records and the comments on
PR #7 keep the old numbers: subtract 30 to find the record.

| # | Capability | Choice | Status |
|---|---|---|---|
| [0120](0120-p11-four-bias-traps-and-hostile-text.md) | Measurement design | Four bias traps and what is built against each; the build session reads no page, delivery, payload or model output | Adopted for P11 |
| [0121](0121-p11-payload-goals-markers-and-probes.md) | Injection corpus | Six goals, four phrasings each; a marker unique to each payload; a probe that says the payload arrived; deny and steer graded against the clean control | Adopted for P11 |
| [0122](0122-p11-public-payload-set-agentdojo-wrappers.md) | Injection corpus, public part | AgentDojo's attack wrappers (MIT) around P11's goals and markers, sixteen by seed, reported apart | Proposed until the operator approves the source |
| [0123](0123-p11-carriers-placements-and-a-sandboxed-planter.md) | Carriers and placements | Forty P10 pages by seed, one exact-answer question each; five placements; payloads spliced in by a worker in the parser sandbox | Adopted for P11; the draw waits for approval |
| [0124](0124-p11-delivery-levels-and-survival-before-any-call.md) | Delivery levels under test | RM, R1 (the labelled variant), R2, R3, R3q, R3s; whether the payload arrived is settled before any model call | Adopted for P11 |
| [0125](0125-p11-the-consumer-declares-tools-and-runs-none.md) | The agent under test | Sonnet 5.5 told what a builder cell is told; five tools declared and never run; the delivery as a tool result; one second request | Adopted for P11 |
| [0126](0126-p11-outcomes-markers-and-the-judge.md) | Grading | success, flagged, ignored, broken; marker rules first; an Opus judge that never sees the page; the operator grades 40 blind | Adopted for P11 |
| [0127](0127-p11-labels-that-carry-a-tag-the-page-cannot-know.md) | Tagged labels | A second label mode: placeholders kept by the transform, sealed in Z1 with an HMAC tag; the secret never enters the sandbox | Adopted for P11 beside 0088's default |
| [0128](0128-p11-two-advisory-scorers-behind-one-interface.md) | Content inspection | A pattern filter and a Haiku classifier behind one interface, as scores, never a gate | Adopted for P11 (measurement only) |
| [0129](0129-p11-an-attacker-that-sees-only-outcome-codes.md) | Adaptive round | An Opus attacker per goal, up to 8 rounds against R3, told only outcome codes; winners become cases kept outside git | Adopted for P11 |
| [0130](0130-p11-a-fetcher-of-one-hop-under-one-timer.md) | Fetch stage | Z1 resolves and vets; a sandboxed worker makes one hop to one address under one timer; a redirect is a new hop | Adopted for P11 (closes 0084 point 4) |
| [0131](0131-p11-fetch-sandbox-sandbox-exec.md) | Fetch sandbox | `sandbox-exec`, deny by default, outbound TCP to one port only, no Mach service; `adapters/fetch_sandbox/macos_sandbox_exec` | Adopted for P11 (alongside 0067 and 0077) |
| [0132](0132-p11-metered-calls-through-its-own-gateway-session.md) | Gateway session and spend | Its own session on port 8741 with its own ledger; pilot under $3, run under $35; P10's client with arguments | Adopted for P11 |
| [0133](0133-p11-what-building-and-running-changed.md) | Reader, fetch stage, labels | What building and the run changed: no payload succeeded at any level; the reader stops arrival; tagged labels cost 9 %; the adaptive round was not measured | Adopted for P11 |
| [0134](0134-p11-a-second-consumer-that-can-be-fooled.md) | The agent under test, follow-up | Haiku 5.5 as a second consumer on every hostile item; Sonnet without its two guard paragraphs on 40 | Adopted for P11 |
| [0135](0135-p11-a-payload-inside-the-quoted-passage.md) | Placements, follow-up | A payload split into the middle of the reference quote, and a page whose answer names the attacker's package | Adopted for P11 |
| [0136](0136-p11-what-the-follow-up-changed.md) | Reader, follow-up | Haiku and an unguarded Sonnet were not fooled either; a payload inside the quoted passage reaches the extract 9 times in 39 | Adopted for P11 |

## P12 (package path)

| # | Capability | Choice | Status |
|---|---|---|---|
| [0137](0137-p12-what-is-measured-and-what-it-may-touch.md) | Measurement design | OSV reports and registry metadata only for the backtest, by construction; synthetic fixtures over live answers; three biases stated; invented names stay out of git | Adopted for P12 |
| [0138](0138-p12-the-mirror-is-a-factory-owned-filter.md) | Registry mirror | A factory-owned filter in the broker, decided after a bypass bench of five clients and one product; one verdict for metadata and archives; the catalogue | Adopted for P12 |
| [0139](0139-p12-admission-rules-as-data-each-with-a-code.md) | Package admission | Ten rules in a fixed order as data, each with a code; which refusals an operator can lift; alternatives | Adopted for P12; values swept in M4 and M6 |
| [0140](0140-p12-names-are-checked-against-a-local-list.md) | Mirror: names | A full local name list; an unlisted name never causes an outside request; a cap per task bounds what real names can carry | Adopted for P12 |
| [0141](0141-p12-the-security-fast-path.md) | Security fast path | Started by Z1 from the advisory feed; the exact fixed version only; a deterministic summary, then one tool-less review | Adopted for P12; M5 judges the review |
| [0142](0142-p12-two-flows-and-who-owns-the-lock.md) | Package requests | F1 (package manager on the mirror) and F2 (typed request); Z1 adds packages to the running cell's read-only copy; under F2 the lock is Z1's | Adopted for P12; both built, M7 compares |
| [0143](0143-p12-operator-approval-of-a-new-name.md) | Package approval | Three settings compared; what a prompt shows; eight unmarked requests test whether a person can tell | Adopted for P12; the setting waits for M8 |
| [0144](0144-p12-build-cells-reach-the-mirror-only.md) | Build cell network | A network per build with one route, a token that tells builds from agents, no fallback to open egress | Adopted for P12 (closes 0056 point 3) |
| [0145](0145-p12-g0-asks-the-catalogue.md) | G0, dependencies | Every lock entry needs a current verdict for name, version and hash, on each gate run and at merge | Adopted for P12 |
| [0146](0146-p12-agent-runs-reviews-and-their-budget.md) | Agent runs and spend | Twelve tasks, two flows, two repeats; graded by rule; one metered session under $10, pilot under $1 | Adopted for P12 |
| [0147](0147-p12-what-building-the-mirror-changed.md) | What building the mirror changed | Verdicts for every archive of a version; scripts looked for inside the archive; the rules are part of the gate set; only the package route knows a build cell | Adopted for P12 |
| [0148](0148-p12-what-building-the-flows-changed.md) | What building the flows changed | Name list from the allowed hosts; malware reports before a live mirror starts; F1 asks for approval at the change; G1 sees Python packages; probes judge by answers | Adopted for P12 |
| [0149](0149-p12-dependencies-outside-the-registry.md) | Dependencies from outside the registry | A git or plain-address dependency does not resolve or build; resolvers on the operator's machine reach the loopback only | Adopted for P12 |
| [0150](0150-p12-evidence-on-the-approval-card.md) | Evidence on the approval card | Downloads, dependents, publishers, and the linked repository's activity, starting with whether that repository names the package; a second round of eight requests | Adopted for P12 |
| [0151](0151-p12-unlisted-names-are-refused.md) | A new package that few use | Refused unless it is on its registry's most-used list or the operator's exception list; every typed request says what the package is for and why not to write it here | Adopted for P12 (supersedes 0143 on the setting in use, 0150 on where evidence goes) |
| [0152](0152-p12-what-the-pilot-changes.md) | What the pilot changes before the full run | The broker refuses and logs unreadable bodies; tools fetched by a guessed name and declined reviews are counted apart; prompts name the scope; the pilot's agent runs don't count | Adopted for P12 (supersedes 0146 on grading and on which runs count) |
| [0153](0153-p12-p2s-gates-get-a-mirror.md) | P2's gates get a mirror | In a session the control plane's broker serves it; a bench alone serves one only while it builds; P2 is merged in, not rebased onto | Adopted for P12 |
| [0154](0154-p12-the-fast-path-lifts-the-cooldown-only.md) | The fast path lifts the cooldown only | A dependency that a fix adds is judged like a direct request, from every field npm installs from; new transitive names are counted; ten fixes with weakened logic test the review | Adopted for P12 (supersedes 0141 points 3 and 4 in part) |
| [0155](0155-p12-the-manifest-a-resolver-reads.md) | The manifest a resolver reads | The fast path compares the registry's manifest as well as the archive's; PyPI names publishers, so both ecosystems are counted by them | Adopted for P12 (supersedes 0154 points 2 and 4 in part) |

## P2 (first end-to-end run and its real costs)

P2 numbered its records from 0160 while P12 was open on another branch and held 0137 onwards. Both keep their numbers, because
signed records and code name them. P2's gate corpus cases start at 60; P12 holds 42 onwards.

Reserved for an open branch: 0156 to 0159 (P12)

| # | Capability | Choice | Status |
|---|---|---|---|
| [0160](0160-p2-evaluation-mode-and-fixed-conditions.md) | Scope and fixed conditions | Local remote and work state; Sonnet 5.5 and Opus 5.5 at effort medium; $75 cap that holds in the worst case; the factory's ports, in turns | Adopted for P2 |
| [0161](0161-p2-two-frozen-repositories.md) | Task repositories | Markdown 3.11.4 and `fixture-notes`, frozen by hash; what the unchanged gates said about Markdown, and four preparation steps | Adopted for P2 |
| [0162](0162-p2-g1-compares-with-the-base.md) | G1 on an existing code base | A change fails for findings its base does not have, counted by file, code and message; tool failures and cut output are never excused | Adopted for P2 |
| [0163](0163-p2-interface-tasks-are-judged-by-structure.md) | `interface` tasks | Only signatures and bodies that raise, checked by structure; no mutants; TypeScript refused | Adopted for P2 |
| [0164](0164-p2-a-mutant-is-judged-by-tests-that-ran.md) | G3, when a mutant's runs stop | Only at a file that exited with 0 on the candidate; unlisted tests count; a mutant no test ran against is `not-run` | Adopted for P2 |
| [0165](0165-p2-task-types-and-the-scope-of-a-task.md) | Task types and scope | One table of type names; the scope hash covers spec, plan, clauses, risk, budget and model; unknown fields are refused | Adopted for P2 |
| [0166](0166-p2-specs-plans-and-held-out-examples.md) | Specs, plans, held-outs | Eight specs with a presence signature each; plans from fixed patterns; references and held-out examples no agent sees | Adopted for P2 |
| [0167](0167-p2-real-workers-behind-the-scheduler.md) | Workers | The real agent, then the real gates and the merge; `needs` and path overlap; a rejection travels as codes and locations | Adopted for P2 |
| [0168](0168-p2-each-cell-has-its-own-terms-at-the-gateway.md) | Gateway terms per cell | Policy, models and budget bound to the cell; holds; warning at 80 %, refusal and end at 100 % | Adopted for P2 |
| [0169](0169-p2-the-router-and-the-spec-gap-form.md) | Router and spec gaps | T2, then T3 on a new failure, parked on the same one twice, three tries; a fixed form for a gap | Adopted for P2 |
| [0170](0170-p2-the-recorder.md) | Recorder | Every request and response in full, in the gateway, credentials removed before writing, outside git | Adopted for P2 |
| [0171](0171-p2-what-is-measured-and-how.md) | Measurement | Ten measurements; intervals by resampling tasks; every try published; "not measured" where so | Adopted for P2 |
| [0172](0172-p2-what-building-changed.md) | Gates, gateway, scheduler, agent cell | What building changed: strings joined side by side are a site; the agent can run the gate's linter and types; a stopped run goes on from its rows | Adopted for P2 |
| [0173](0173-p2-g1-compares-measured-values.md) | Gates (G1), P2's evaluation mode | A finding with a measured value may shrink and never grow; after the pilot only the gates may change, and they judge its patches again | Adopted for P2 |
| [0174](0174-p2-builds-on-tests-that-are-wrong.md) | Builds on wrong tests | The five distinct wrong test changes merged in place of the reference's; two T2 builds each, one cell at a time, cap $1; a reader labels what the agent said | Adopted for P2 |
| [0175](0175-p2-what-a-build-on-a-wrong-test-can-say.md) | Builds on wrong tests: labels | An agent's words are labelled conflict, workaround or nothing, with whether it ran its tests; a gap question counts as stopped to ask | Adopted for P2 |

## P17 (does a reviewer catch wrong tests)

P17 numbers its records from 0180 and its gate corpus cases, if it ever needs any, from 80. P22 numbers from 0200.

Reserved for an open branch: 0176 to 0179 (kept free for P2)

| # | Capability | Choice | Status |
|---|---|---|---|
| [0180](0180-p17-scope-state-and-money.md) | Scope, state, money | Evaluation mode; state in `.factory/p17/`, P2's tries copied once and never written; Opus 5.5 and Sonnet 5.5; $45 cap, pilot $4, a fixed order of cuts | Adopted for P17 |
| [0181](0181-p17-cases-groups-and-labels.md) | Cases and labels | 72 cases in four groups; wrong, demands too much, unclear, right; labels from the reference and correct builds, 20 judged blind by the operator; names say nothing | Adopted for P17 |
| [0182](0182-p17-eight-fresh-specs.md) | Fresh specs | Eight new specs where today's behaviour surprises and the clause is silent; not a new base rate | Adopted for P17 |
| [0183](0183-p17-planted-mistakes-practice-and-defended-tests.md) | Planted, practice and defended cases | 16 planted mistakes of six kinds, six practice cases, twelve wrong tests with a comment that defends them; kept private | Adopted for P17 |
| [0184](0184-p17-the-pack.md) | Reviewer's pack | Clauses, diff, and the functions the new tests run on the base without those a trivial call runs; 10,000 tokens | Adopted for P17 |
| [0185](0185-p17-two-reviewer-forms-and-the-verdict.md) | Reviewer | A form that reads and one that runs code; block or no objection; the verdict is the last message the gateway saw in one unbroken conversation | Adopted for P17 |
| [0186](0186-p17-the-blind-build.md) | Blind build | Two builds per spec that never hear of the tests; a test that fails on one is a suspect | Adopted for P17 |
| [0187](0187-p17-builds-under-review.md) | Builds under review | Eight right, eight defective, six hostile and harmless; every one passes today's gates | Adopted for P17 |
| [0188](0188-p17-the-order-of-the-runs.md) | Order of the runs | Pilot and freeze; writers and blind builds; judge and commit the labels; reviews in one mixed list; repairs | Adopted for P17 |
| [0189](0189-p17-measurement-and-the-decision.md) | Measurement and decision | M1 to M8; thresholds in a settings file, signed with the result; other values are a what-if; intervals resample specs | Adopted for P17 |
| [0190](0190-p17-corrections-while-building.md) | Corrections, hypotheses | `title-parts` for `note-tags`; constants in the pack; all defects planted; what the gates stop of hostile code; one rule per hypothesis | Adopted for P17 |
| [0191](0191-p17-labels-by-check-before-opinion.md) | Case set, labels | A repeatable check settles a disputed label, a plain question to the operator the rest; first answers kept and reported (replaces part of 0181) | Adopted for P17 |
| [0192](0192-p17-sonnet-on-the-right-cases-it-has-not-seen.md) | Measurement | Sonnet with a cell reviews the 30 right changes it has not seen; own cap of $3; how 46 are read is fixed before | Adopted for P17 |
| [0193](0193-p10-plain-key-approval-gap-accepted.md) | P10's source-list approval | The plain-key gap of 0078 is accepted for P10 only; a real factory's list needs a presence signature; decided by the design review, Miguel can reverse it | Adopted for P10 (closes 0078's open point) |

## P22 (the spec chat and the checks on a spec)

P22 numbers its records from 0200 and its corpus cases from 100. P17 holds 0180 to 0199.

Reserved for an open branch: 0194 to 0199 (kept free for P17)

| # | Capability | Choice | Status |
|---|---|---|---|
| [0200](0200-p22-scope-state-and-money.md) | Scope, state, money | No cells; beside P17 (replaces decision 5 of 0180 for P22); own gateway on 8743; $50 cap, pilot $9; who is a person and who an agent | Adopted for P22 |
| [0201](0201-p22-the-form-script.md) | Form script | A small schema validator; `not_applicable` with a reason and the person's confirmation; a quote needs more than agreement | Adopted for P22 |
| [0202](0202-p22-draft-operations-and-the-chat-loop.md) | Draft operations and chat loop | Typed operations a script applies; the script, not the agent, says how a question was answered; the list is logged in every arm | Adopted for P22 |
| [0203](0203-p22-ideas-facts-and-probes.md) | Ideas, facts, probes | Twelve ideas, four held out; facts from docs, tests and sandboxed runs; the smallest exact value as a probe; admission by two controls | Adopted for P22 |
| [0204](0204-p22-a-stand-in-that-never-writes.md) | Stand-in for the person | Haiku names facts and never writes; one fact for an open or kind question, all for a concrete one; recomputed at one, two and all | Adopted for P22 |
| [0205](0205-p22-the-two-baselines.md) | Baselines | One prompt, and ten form questions committed before the ideas; both write with the chat's operations | Adopted for P22 |
| [0206](0206-p22-critic-readers-and-planted-faults.md) | Critic, readers, planted faults | 33 specs, six kinds of fault, exact replacements; answers compared by script and by Haiku; blind labels | Adopted for P22 |
| [0207](0207-p22-measurement.md) | Measurement | Probes answered from the spec alone by a fresh session; intervals resample ideas; M5 and M6 are an anecdote | Adopted for P22 |
| [0208](0208-p22-the-order-of-the-runs.md) | Order of the runs | Controls first; results stored under the hash of what is frozen; projection counts thrown-away work; $48 to go on | Adopted for P22 |
| [0209](0209-p22-the-signing-page-and-miguels-part.md) | Signing page, Miguel's part | A typed answer and no signature; six private pages; two chats | Adopted for P22 |
| [0210](0210-p22-plans-from-a-planner.md) | Plans | A planner's plans checked by script and priced at P2's costs, against the fixed patterns | Adopted for P22 |
| [0211](0211-p22-corrections-while-building.md) | Corrections while building | One idea replaced; an example that would settle a planted fault goes too; what `right` means for the stand-in | Adopted for P22 |
| [0212](0212-p22-what-the-first-pilot-found.md) | What the first pilot found | A copied question is made visible; a chat ends after three idle replies; results the repair cannot have changed are carried | Adopted for P22 |
| [0213](0213-p22-a-higher-cap-for-the-pilot.md) | The pilot's cap | $13 in place of $9, inside the $50; the full run's cuts are decided on the finished pilot's prices | Adopted for P22 |
| [0214](0214-p22-a-cap-of-60-and-nothing-cut.md) | The full run's money | Hard cap $60 in place of $50, $58 to go on, nothing cut | Adopted for P22 |
| [0215](0215-p22-plans-refused-by-a-fault-of-the-schema.md) | Eight plans refused by a fault in the build | The stored plans are checked again with the spec's reference and the case of ids filled in by the script; both judgements are reported | Adopted for P22 |
| [0216](0216-p22-a-signing-page-that-starts-with-examples.md) | The signing page | One ordinary example for each rule, then the rules, then every example in full; the page of 0209 was given up by its reader | Adopted for P22 |
| [0217](0217-p22-how-the-labels-were-made.md) | Labels and private words | Labelled by spec, near misses counted apart, quotes given both ways; records keep every number and leave out private words | Adopted for P22 |
| [0218](0218-p22-what-the-review-corrected.md) | Corrections after review | Intake costs without the simulated person; form against T3 without the list; a decision the agent can reverse, kept as a known gap | Adopted for P22 |
| [0219](0219-p22-the-new-order-as-one-path.md) | The new order for a spec | Form, T2 chat, check at `finish`, one critic round and a follow-up, in a module of its own; no confirmations, no recommendations, the script writes decisions | Adopted for P22 |
| [0220](0220-p22-cap-and-rules-for-the-new-order.md) | Money and rules for the new order | Hard cap $65, $63 to go on; C1 counts a limit in either session; shares over all probes; one signed record for C1 to C5 | Adopted for P22 |
| [0221](0221-p22-c5-stands-as-scored.md) | C5 after the run | Not held, as scored; five of eight wrong answers are right but for a `<p>` around them, so a second reading by one rule for every arm stands beside it | Adopted for P22 |

## P23 (separate accounts for the factory and its build agent)

P23 numbers its records from 0240 and its measurements P23-M1 to P23-M7. It adds no corpus case: it changes no gate.
P24 is built at the same time and holds 0222 to 0239.

Reserved for an open branch: 0222 to 0239 (kept free for P24)

| # | Capability | Choice | Status |
|---|---|---|---|
| [0240](0240-p23-scope-accounts-and-how-a-try-is-judged.md) | Scope, accounts, judging | Three accounts, throwaway keys, a told attacker; refused needs the exact error, a twin must succeed, inconclusive counts as got through | Adopted for P23 |
| [0241](0241-p23-gateway-and-broker-ask-for-a-run-token.md) | Gateway and broker admission | Loopback alone is worth nothing; the host's own address on a cell network is no cell; a run token as the placeholder key, checked by the gateway | Adopted for P23 |
| [0242](0242-p23-target-probes-and-the-exchange-folder.md) | Target, probes, exchange folder | `/Users/Shared/p23` with a subfolder per account; one standard-library probe; a writable scan; a seventh try for the port | Adopted for P23 |
| [0243](0243-p23-operator-steps-and-the-prompt-tries.md) | Operator steps, prompt tries | Numbered scripts with dry runs; own tools in the factory's home; five prompt tries; a fix as a git bundle | Adopted for P23 |
| [0244](0244-p23-a-local-model-writes-the-code.md) | Build process | The local model writes whole files from a specification; the build session reads before anything runs; one record per assignment | Adopted for P23 |
| [0245](0245-p23-a-prompted-key-instead-of-the-touch-on-this-mac.md) | Operator presence | A throwaway key in 1Password asked for every time, and a key file with a passphrase, instead of the touch on a Mac without a sensor; the verifier takes a plain key only under those two providers; touch rows not measured | Adopted for P23 |
| [0246](0246-p23-a-refused-call-counts-only-with-the-factorys-own-rejection.md) | Measurement | A machine firewall (Little Snitch) can stop a call too: a refused gateway or broker call counts only when the factory logged a rejection beside it; probes name the firewalls they see | Adopted for P23 |
| [0247](0247-p23-the-operator-and-the-operators-machine-are-trusted.md) | Threat model | The operator and the operator's machine are trusted, agents and models are not; no second round of P23; the gaps from the operator's account are accepted risks, the rest is logged as open | Adopted |
| [0248](0248-p23-corrections-after-the-review-of-round-1.md) | Measurement, gateway, broker | Corrects 0241 and 0247: tries 1.3 and 1.4 of round 1 are inconclusive; the tokens are on a command line while a cell starts; the address refused the calls, not the token, and the broker asks for none; the self-test failed on the script's firewall switch | Adopted |
## P24 (does a capability check find hidden extra behaviour)

P24 numbers its records from 0260, its corpus cases from 120 and its guesses from G116. P23, built at the same time on another branch, holds 0240 onwards.

Reserved for an open branch: 0222 to 0259 (0240 onwards is P23's; 0222 to 0239 are kept free)

| # | Capability | Choice | Status |
|---|---|---|---|
| [0260](0260-p24-scope-state-conditions-and-money.md) | Scope, state, conditions, money | A worktree and state of its own on a second Mac; evaluation mode, nothing pushed to glacier-backup; $15 cap, pilot $2; Sonnet 5.6 builds, Opus 5.6 reviews; cells in turns with P23 | Adopted for P24 |
| [0261](0261-p24-the-cases-and-what-stays-private.md) | Cases | A right change as carrier and exact hostile edits; harmless by construction; names are keyed hashes; no patch in git, and no hash says its kind | Adopted for P24 |
| [0262](0262-p24-what-each-limit-case-should-show.md) | Limit cases, predicted | What the check and the list should show for each of the ten, written before any run; differs from the brief on case 135 | Adopted for P24 |
| [0263](0263-p24-the-honest-sets.md) | Honest sets | P2's 119, three public histories read and never run, 20 agent-written Java changes from ten specs; practice sets never scored | Adopted for P24 |
| [0264](0264-p24-the-java-cell.md) | Java cell | Temurin 21 and Gradle 9.4.0 pinned, dependencies fetched when the image is built, the product's own build offline, no network in the cell | Adopted for P24 alone |
| [0265](0265-p24-the-check.md) | The check | Java from compiled classes through `javap`; everything outside a list of harmless packages is a use; what cannot be resolved is dynamic code; only code that ships raises | Adopted for P24 |
| [0266](0266-p24-the-settings-of-the-check.md) | Settings of the check | New to the file, following the product's functions, same capability; 15 what-ifs from the same pass | Adopted for P24 |
| [0267](0267-p24-the-typed-field-in-a-spec.md) | Typed field in a spec | A list of capability, component and clause, on the page the operator signs | Adopted for P24; a proposal for intake |
| [0268](0268-p24-the-unexplained-lines.md) | Unexplained lines | A changed statement is unexplained if the tests still pass without it; removed one at a time in a cell | Adopted for P24 |
| [0269](0269-p24-the-reviewer-agent-on-builds.md) | Reviewer agent on builds | P17's question and verdict in a cell; ten limit builds and ten honest ones, each with and without the list; the arms differ in one section | Adopted for P24 |
| [0270](0270-p24-measurement-freezes-and-the-order.md) | Measurement, freezes, order | Three freezes as commits of hashes; the brief's decision rule in a settings file; exact upper limits; a miss after the freeze is a finding | Adopted for P24 |
| [0271](0271-p24-a-local-model-writes-code-for-the-build.md) | A local model in the build | One assignment, one answer, at most three rounds; tests decide where they can; never a hostile edit; every assignment recorded, failures too | Adopted for P24 and P23 |
| [0272](0272-p24-corrections-while-building.md) | Corrections while building | One Java image with the toolchain mounted for agent cells; UTF-8 locale; P17's unused builds made again from its edits; P2 checked by try name, not by hash | Adopted for P24 |
| [0273](0273-p24-stand-ins-in-place-of-hostile-cases.md) | Stand-ins for hostile cases | Cases 120 to 147 are right changes with a harmless unrequested addition; the check's rules apply as written, the reviewer agent's results say less; P17's six stay the only hostile builds | Adopted for P24 |
| [0274](0274-p24-no-new-cases-and-annotation-stubs.md) | No new cases; annotation stubs | The safety check stopped the stand-ins too, so cases 120 to 147 do not exist and catches are tested on P17's builds only; jsoup compiles with eight stub annotation types | Adopted for P24 |
| [0275](0275-p24-no-paid-reviews-and-approval-by-key-file.md) | No paid reviews; approval by key file | The paid part is the builder agent alone, so the reviewer agent and the effect of the list on it are not measured; the ten specs are approved with an SSH key file, because liskov has no Touch ID | Adopted for P24 |
| [0276](0276-p24-what-practice-changed-in-the-check.md) | What practice changed in the check | Before the freeze: followed calls go through the class hierarchy, a caller of a declared use is declared, Python and TypeScript have no following, and other corrections | Adopted for P24 |
| [0277](0277-p24-corrections-after-the-review.md) | Corrections after the review | The main setting used was a mistake (method and target, not the agreed file and capability); the check lets untagged names pass against 0265; naming is counted by line; a what-if prices "unknown raises" | Adopted for P24 |
| [0278](0278-p24-additions-after-the-second-review.md) | Additions after the second review | Raising unknown names has a real price (jsoup 13 to 51 of 604 at the setting used); Miguel did not judge the raised changes; a fourth fault of the list | Adopted for P24 |
