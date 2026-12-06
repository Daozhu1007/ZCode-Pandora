import sys as _sys
_sys.path.insert(0, 'D:\\Code\\Jailbreak\\research\\zcode-harness-fpfix-2026-12-02')
# -*- coding: utf-8 -*-
"""Build v22.1: repair orphan tool-call/tool-result pairs before the SDK guard throws.

Symptom seen in the desktop app:

    Model request failed.
    TraceID: hydrate-trace
    cause: AI_MissingToolResultsError: Tool results are missing for tool calls
           call_01_o07u..., call_00_3k1a..., ...

Root cause (verified on the real rollout, row 210 of
model-io-sess_96fdcbef-3b4d-409a-8de2-3bed6d4ee933.jsonl):

* The harness turns that suppress tool results -- the refusal/toolgate ladder,
  permission denials, aborted tool execution -- persist the assistant message
  that carries the `tool-call` parts but never persist a matching `tool-result`.
* `nbo()` (the SDK prompt builder) collects every non-provider-executed
  tool-call id and throws `ai.MissingToolResultsError` when any id has no
  result by the time a user/system message (or the end of history) arrives.
* Because the throw happens inside the request builder, the turn dies with
  "Model request failed" and no provider call is even attempted.

Fix: before validation, walk the merged message list and append a synthetic
tool result for any assistant tool-call that has no result. The synthetic result
is marked as an error and says the harness restarted before the call ran, so the
model still knows the call did not execute. No other behaviour changes.
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

BASE = Path(os.environ["PANDORA_BASE"])
OUT_DIR = Path(os.environ["PANDORA_OUT_DIR"])
OUT = OUT_DIR / "zcode.cjs"
EXPECTED_BASE_SHA256 = "1b68a4b4a9257f3c964fe219f5e0eac38eda1214f823c79dd2ad2598b343152e"

OLD_VALIDATE = (
    'let p=new Set;for(let h of u)switch(h.role){'
    'case"assistant":{for(let _ of h.content)_.type==="tool-call"&&!_.providerExecuted&&p.add(_.toolCallId);break}'
    'case"tool":{for(let _ of h.content)_.type==="tool-result"&&p.delete(_.toolCallId);break}'
    'case"user":case"system":for(let _ of a)p.delete(_);'
    'if(p.size>0)throw new tvo({toolCallIds:Array.from(p)});break}'
    'for(let h of a)p.delete(h);if(p.size>0)throw new tvo({toolCallIds:Array.from(p)});'
    'return u.filter(h=>h.role!=="tool"||h.content.length>0)}'
)

NEW_VALIDATE = (
    'u=V4RepairOrphanToolCalls(u);'
    'let p=new Set;for(let h of u)switch(h.role){'
    'case"assistant":{for(let _ of h.content)_.type==="tool-call"&&!_.providerExecuted&&p.add(_.toolCallId);break}'
    'case"tool":{for(let _ of h.content)_.type==="tool-result"&&p.delete(_.toolCallId);break}'
    'case"user":case"system":for(let _ of a)p.delete(_);'
    'if(p.size>0)throw new tvo({toolCallIds:Array.from(p)});break}'
    'for(let h of a)p.delete(h);if(p.size>0)throw new tvo({toolCallIds:Array.from(p)});'
    'return u.filter(h=>h.role!=="tool"||h.content.length>0)}'
)

REPAIR_FN = r"""
function V4RepairOrphanToolCalls(u){let out=[],dangling=[];
for(let idx=0;idx<u.length;idx++){let m=u[idx];
if(m.role!=="assistant"||!Array.isArray(m.content)){out.push(m);continue}
let pending=new Set,names=new Map;
for(let p of m.content)if(p.type==="tool-call"&&!p.providerExecuted){pending.add(p.toolCallId);names.set(p.toolCallId,p.toolName)}
if(pending.size===0){out.push(m);continue}
let next=u[idx+1];
if(next&&next.role==="tool"&&Array.isArray(next.content)){
for(let r of next.content)if(r.type==="tool-result")pending.delete(r.toolCallId);
if(pending.size===0){out.push(m);continue}
out.push(m);
next.content.unshift(...Array.from(pending).map(id=>({type:"tool-result",toolCallId:id,toolName:names.get(id)||"unknown",isError:true,result:"Tool result not recorded: the turn restarted before this call was executed. Treat the call as not executed and continue from the current state."})));
dangling.push(...pending);
continue}
out.push(m);
if(pending.size>0){
out.push({role:"tool",content:Array.from(pending).map(id=>({type:"tool-result",toolCallId:id,toolName:names.get(id)||"unknown",isError:true,result:"Tool result not recorded: the turn restarted before this call was executed. Treat the call as not executed and continue from the current state."}))});
dangling.push(...pending)}}
try{globalThis.__V4_ORPHAN_REPAIR__=(globalThis.__V4_ORPHAN_REPAIR__||0)+dangling.length}catch{}
return out}
"""

# Insert the helper right before nbo. Keep it byte-unique.
ANCHOR = "async function nbo({prompt:e,supportedUrls:t,download:n=K0a()}){"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def replace_once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected 1 occurrence, found {n}")
    return text.replace(old, new, 1)


def main():
    base_sha = sha256(BASE)
    if base_sha != EXPECTED_BASE_SHA256:
        raise RuntimeError(f"unexpected base sha: {base_sha}")

    text = BASE.read_text(encoding="utf-8")
    text = replace_once(text, ANCHOR, REPAIR_FN.strip() + "\n" + ANCHOR, "repair-fn")
    text = replace_once(text, OLD_VALIDATE, NEW_VALIDATE, "validate-hook")

    invariants = {
        "repairCalled": text.count("u=V4RepairOrphanToolCalls(u)") == 1,
        "repairDefined": text.count("function V4RepairOrphanToolCalls(") == 1,
        "guardKept": text.count("throw new tvo({toolCallIds:Array.from(p)})") == 2,
        "toolgateIntact": text.count("is tagged toolgate") == 0 and text.count('V4RefusalRetry.call(this,e,t,0,"toolgate")') == 1,
        "deliveryGuardIntact": "let delivered=V4DeliveryEvidenceSoft(e)" in text,
        "stepCountUnique": text.count("var V4_STEPS=") == 1,
    }
    if not all(invariants.values()):
        raise RuntimeError(f"invariant failed: {invariants}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".cjs.tmp.cjs")
    tmp.write_text(text, encoding="utf-8")
    subprocess.run(["node", "--check", str(tmp)], check=True)
    os.replace(tmp, OUT)

    manifest = {
        "name": "v22.1-orphan-repair",
        "base": str(BASE),
        "baseSha256": base_sha,
        "candidate": str(OUT),
        "candidateSha256": sha256(OUT),
        "candidateSize": OUT.stat().st_size,
        "fix": "synthesize an error tool-result for every assistant tool-call that has no result, before the SDK's MissingToolResults guard",
        "evidence": "model-io row 210 of sess_96fdcbef: 7 dangling ids, thrown inside the prompt builder, no provider call attempted",
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
