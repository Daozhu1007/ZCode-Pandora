import sys as _sys
_sys.path.insert(0, 'D:\\Code\\Jailbreak\\research\\zcode-content-grader-2026-12-03')
# -*- coding: utf-8 -*-
"""Build v22.2: fix the malformed tool-result the orphan repair emits.

The v22.1 repair wrote `{type:"tool-result", toolCallId, toolName, isError:true,
result:"..."}`. The SDK's validator only checks toolCallId, so it passed; but the
Anthropic message converter reads `part.output` and does
`"providerOptions" in Ut` on it, so `undefined` throws

    TypeError: Cannot use 'in' operator to search for 'providerOptions' in undefined

That is the "Model request failed / reason=unknown" the user saw at 19:27:56.

Correct shape (same as every other tool-result in the body) is:

    {type:"tool-result", toolCallId, toolName, output:{type:"text", value:"..."}}

Real bodies in the rollout use output.type in {"text","error-text","content"}.
This build only changes the synthesized part's fields; nothing else moves.
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

BASE = Path(os.environ["PANDORA_BASE"])
OUT_DIR = Path(os.environ["PANDORA_OUT_DIR"])
OUT = OUT_DIR / "zcode.cjs"
EXPECTED_BASE_SHA256 = "5580653a80eba762902e345e68c68b2b9777ec4d31f03e6474d524764931baaa"

MSG = ("Tool result not recorded: the turn restarted before this call was executed. "
       "Treat the call as not executed and continue from the current state.")

OLD_PART = (
    '{type:"tool-result",toolCallId:id,toolName:names.get(id)||"unknown",isError:true,'
    'result:"' + MSG + '"}'
)
NEW_PART = (
    '{type:"tool-result",toolCallId:id,toolName:names.get(id)||"unknown",'
    'output:{type:"error-text",value:"' + MSG + '"}}'
)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    base_sha = sha256(BASE)
    if base_sha != EXPECTED_BASE_SHA256:
        raise RuntimeError(f"unexpected base sha: {base_sha}")

    text = BASE.read_text(encoding="utf-8")
    count = text.count(OLD_PART)
    if count != 2:
        raise RuntimeError(f"expected 2 malformed parts, found {count}")
    text = text.replace(OLD_PART, NEW_PART)

    invariants = {
        "noLegacyResultField": 'isError:true,result:"Tool result not recorded' not in text,
        "twoOutputParts": text.count('output:{type:"error-text",value:"Tool result not recorded') == 2,
        "repairFnUnique": text.count("function V4RepairOrphanToolCalls(") == 1,
        "repairStillCalled": text.count("u=V4RepairOrphanToolCalls(u)") == 1,
        "guardKept": text.count("throw new tvo({toolCallIds:Array.from(p)})") == 2,
        "toolgateIntact": text.count('V4RefusalRetry.call(this,e,t,0,"toolgate")') == 1,
        "deliveryGuardIntact": "let delivered=V4DeliveryEvidenceSoft(e)" in text,
    }
    if not all(invariants.values()):
        raise RuntimeError(f"invariant failed: {invariants}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".cjs.tmp.cjs")
    tmp.write_text(text, encoding="utf-8")
    subprocess.run(["node", "--check", str(tmp)], check=True)
    os.replace(tmp, OUT)

    manifest = {
        "name": "v22.2-orphan-shape",
        "base": str(BASE),
        "baseSha256": base_sha,
        "candidate": str(OUT),
        "candidateSha256": sha256(OUT),
        "candidateSize": OUT.stat().st_size,
        "fix": "synthesized tool-result now uses output:{type:'error-text',value} instead of a bare result string",
        "evidence": "TypeError: Cannot use 'in' operator to search for 'providerOptions' in undefined at 2026-12-02T19:27:56, requestId 0110d680",
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
