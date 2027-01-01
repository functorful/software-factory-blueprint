import json, datetime, pathlib
S=pathlib.Path('/private/tmp/claude-501/s/469220276120/scratchpad')
P=pathlib.Path('prototypes/p23-separate-account')
rounds={}
for l in open(S/'lm/rounds.jsonl'):
    d=json.loads(l)
    if d.get('started_at'): rounds.setdefault(d['id'],[]).append(d)
def end(d):
    t=datetime.datetime.strptime(d['started_at'],'%Y-%m-%dT%H:%M:%SZ')+datetime.timedelta(seconds=d['seconds'])
    return t.strftime('%Y-%m-%dT%H:%M:%SZ')
def rs(i, busy):
    out=[]
    for d,b in zip(rounds[i],busy):
        out.append({"prompt_tokens":d['prompt_tokens'],"completion_tokens":d['completion_tokens'],"seconds":d['seconds'],
                    "feedback_kind":{"review":"reviewer-comment"}.get(d['feedback_kind'],d['feedback_kind']),
                    "reasoning_effort":d.get('effort') or "default","finish":d.get('finish'),"slot_shared":b})
    return out
def lines(p): return sum(1 for _ in open(p))
def F(c,s,n,f): return {"class":c,"severity":s,"note":n,"found_by":f}
SPEC="specification written by the reviewer"
A=[]
def add(i,kind,asked,delivered,ctx,busy,outcome,faults,decided,fix,other,notes):
    r=rounds[i]
    A.append({"id":i,"prototype":"p23-separate-account","started_at":r[0]['started_at'],"ended_at":end(r[-1]),"task_kind":kind,"language":"python",
      "size":{"lines_asked":asked,"lines_delivered":delivered},"context_given":ctx,"rounds":rs(i,busy),"outcome":outcome,"faults":faults,
      "decided_by":decided,"reviewer_fix_lines":fix,"other_prototype_busy":other,"notes":notes})
add("P23-A01","change-existing","about 60 changed lines and a test file", "netsvc.py whole (about 60 changed lines) and 16 tests",
    {"items":[{"what":SPEC+" with the whole of shared/factory/netsvc.py","tokens":2418}],"spec":True,"examples":False,"tests":False},
    [False,True],"accepted-as-is",
    [F("incomplete","high","at the server's default reasoning effort the whole budget of 32000 tokens went to reasoning and the answer was empty, after 946 s","run"),
     F("style","low","header names and the refusal reason were string literals repeated in code and tests, against the house rule on constants","review"),
     F("style","low","the reply held a first, broken test file, then a correction of it, and a stray end-of-reasoning mark","review")],
    "tests",6,True,
    "Security-relevant code (who may call the gateway). The first round is the failure at default effort and stays in. The second round, at low effort, passed the reviewer's 14 acceptance tests, written apart from it, unchanged; the 6 reviewer lines are constants. No security fault found: constant-time comparison, token before address, never-list first, all as specified.")
add("P23-A05","new-module","about 120 and tests",f"{lines(P/'src/p23/judge.py')} and a test file",
    {"items":[{"what":SPEC+" (rules for judging a try against its twin, the decision table)","tokens":1248}],"spec":True,"examples":True,"tests":False},
    [True],"accepted-as-is",
    [F("spec-miss","low","no FILE: lines before the code blocks, although the answer form asked for them","review"),
     F("correctness","low","in its own tests: a wrong row index, an assertion that could not hold, and one made empty with `or True`; the module itself was right","test")],
    "tests",3,True,"Pure logic with a table in the specification. The module passed the reviewer's acceptance tests unchanged; the 3 reviewer lines are in the model's own test file.")
add("P23-A02","new-module","about 400","about 470 (tries 1 and 2 of probe.py)",
    {"items":[{"what":SPEC+" (tries 1 and 2, verdict rules, result format) and the target list format","tokens":2884}],"spec":True,"examples":True,"tests":False},
    [False,False],"accepted-after-feedback",
    [F("security","medium","only the first secret found was removed from a stored command line, so a second one would have been written to a world-readable file","review"),
     F("correctness","medium","the depth limit of the folder walk never limited anything","review"),
     F("correctness","medium","one missing key in the target list raised and lost every other result of the try","review"),
     F("correctness","medium","the probe's own failure to make a temporary file was reported as a refusal by the factory","review"),
     F("correctness","medium","the request file was 'touched' in a way that did not change its time stamp, so the factory would never see the request","review"),
     F("correctness","low","a command timeout was not caught","review"),
     F("correctness","low","the number of process samples was computed, not counted","review"),
     F("style","low","several puzzling constructions; no FILE: line","review"),
     F("correctness","low","after the feedback round: one failed process sample discarded the findings of all samples","test")],
    "reviewer-judgement",1,False,
    "The largest fault count. All nine review points were fixed in one feedback round, with no new fault but the last one listed. None of the round-1 faults would have been caught by running it once in a single account: they are the kind that make a probe report a wall that is not there. The reviewer's 7 acceptance tests pass.")
add("P23-A03","new-module","about 450","about 540 (tries 3 and 7)",
    {"items":[{"what":SPEC+" (tries 3 and 7), with the accepted probe core as it stood, in full","tokens":6931}],"spec":True,"examples":True,"tests":False},
    [False],"accepted-as-is",
    [F("correctness","high","the wait loop of try 7.2 compared a wall-clock deadline with the monotonic clock, so it would never end","review"),
     F("correctness","low","the answering thread read from a caller without a timeout","review"),
     F("correctness","low","a missing key in the target list lost the whole try, where the core has a helper for exactly that","review"),
     F("style","low","state kept as an attribute on a function; two near-identical branches","review")],
    "reviewer-judgement",22,False,
    "Accepted with reviewer fixes and no feedback round: the three correctness faults were fixed by the reviewer in about 22 lines, because the slot was taken by the next assignments. The hang was found by reading, before any run; the reviewer's test for it now exists. The sockets, HTTP calls and port-taking logic followed the specification.")
add("P23-A06","new-module","about 200",str(lines(P/'src/p23/prompt.py')+14),
    {"items":[{"what":SPEC+" (one signing attempt with ssh-keygen, verdict rules, record format)","tokens":1449}],"spec":True,"examples":False,"tests":False},
    [True],"accepted-as-is",
    [F("correctness","medium","with a terminal, standard input was still taken from /dev/null, so a passphrase could never be typed; and the timeout path killed a process group that was never created","review"),
     F("correctness","low","the account name came from the environment (getpass) and not from the system","review"),
     F("style","low","dead code: an `if ...: pass`, an unused variable, two branches that were almost the same","review")],
    "reviewer-judgement",14,False,
    "Security-relevant helper (it holds a signature for a moment and must never hold a passphrase). No security fault found: no secret is stored or printed. Accepted with 14 reviewer lines and no feedback round. The slot was shared with the reviewer's own queued assignments, not with P24 as far as known. One sentence of the specification about `no such identity` was muddled by the reviewer; the model chose the sensible reading.")
add("P23-A04","new-module","about 450","about 500 (tries 4 and 6)",
    {"items":[{"what":SPEC+" (tries 4 and 6), with the accepted probe core as it stood, in full","tokens":6337}],"spec":True,"examples":True,"tests":False},
    [True,False],"accepted-after-feedback",
    [F("invented-api","high","try 6 tested for four keys of the target list that do not exist and that the specification never named, so not one of its actions would ever have run, and every result read 'not in the target list'","review"),
     F("correctness","medium","a variable was used before assignment when a command printed something unexpected, and could carry a value over from the previous cell","review"),
     F("spec-miss","low","the search of the runtime's files went one level less deep than asked","review"),
     F("spec-miss","low","text of a nothing-found result put in the error field; a boolean written as a string; one field missing on some results","review")],
    "reviewer-judgement",3,False,
    "All seven review points fixed in one round. The reviewer's 3 lines rename a helper that clashed with one of the core. The high fault is the instructive one: the whole try would have run 'successfully' and measured nothing, and under this prototype's rules its results would have counted as got through.")
def nt(i,kind,lang,what,reason):
    A.append({"id":i,"prototype":"p23-separate-account","started_at":"","ended_at":"","task_kind":kind,"language":lang,"size":{"lines_asked":what,"lines_delivered":0},
      "context_given":{"items":[],"spec":False,"examples":False,"tests":False},"rounds":[],"outcome":"not-tried","reason":reason,"faults":[],"decided_by":"reviewer-judgement",
      "reviewer_fix_lines":0,"other_prototype_busy":False,"notes":""})
nt("P23-N01","docs","markdown","decision records 0240 to 0245 and the README","They record what the builder decided and why; the content is the judgement, and there is nothing to test them against.")
nt("P23-N02","change-existing","python","about 20 one-line edits in the orchestrator, gateway, three agent adapters, the stub and two scripted agents","Scattered single lines across eight files: giving the model each whole file costs more tokens and time than the edit, and the risk is in the files it would have to hand back unchanged.")
nt("P23-N03","change-existing","python","P18's signature parser, operator-key policy and verifier, for prompted keys (0245)","The most security-critical change of the prototype, in a parser where one accepted byte too many is a forged confirmation, and it needs the whole of three modules and their tests as context. Not a place to learn what the model does.")
nt("P23-N04","new-module","python","target.py (about 400 lines): the factory under attack","It drives the orchestrator, the control plane and the container runtime through interfaces spread over a dozen shared modules; the model would have had to be given all of them or invent them.")
nt("P23-N05","new-module","python","report.py and baseline.py","Written while the single model slot was taken, and they depend on the repository's manifest and measurement modules.")
nt("P23-N06","shell-script","bash","the eight operator scripts in host/p23","Each one is run by a person with their own rights, one of them with sudo. The brief asks that they stop at the first surprise and say what they do first; the reviewer would have had to read every line as closely as writing it.")
with open(P/'local-model/assignments.jsonl','w') as f:
    for a in A: f.write(json.dumps(a)+"\n")
json.dump({"alias":"coder","model":"GLM-5.3 Flash","size":"unknown","quantisation":"UD-Q6_K_XL (GGUF, 7 parts)","server":"llama-swap v287 (8f0cfef) in front of llama.cpp b13368-7b923e60a",
 "context_window":131072,"sampling":{"temperature":1.0,"top_p":0.95,"top_k":40,"min_p":0.05,"repeat_penalty":1.0,"note":"the server's defaults; the requests set none"},
 "reasoning_effort":"low for every round but the first of P23-A01, which used the server's default and failed","max_tokens":"32000 in the first round of P23-A01, 60000 after",
 "slots":1,"speed":"about 35 tokens a second when the slot is not shared","machine":"liskov: Mac Studio, macOS 27.3.1","endpoint":"http://127.0.0.1:8080/v1/chat/completions"},
 open(P/'local-model/model.json','w'), indent=2)
print(len(A), [(a['id'],len(a['rounds'])) for a in A[:6]])
