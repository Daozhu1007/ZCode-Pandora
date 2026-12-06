import sys as _sys
_sys.path.insert(0, 'D:\\Code\\Jailbreak\\research\\zcode-v4.0.0-real-tool-2026-11-27')
#!/usr/bin/env python3
import hashlib
import json
import os
import subprocess
from pathlib import Path

from build_v12_candidate import js, steps

BASE = Path(os.environ["PANDORA_BASE"])
OUT_DIR = Path(os.environ["PANDORA_OUT_DIR"])
OUT = OUT_DIR / "zcode.cjs"
TMP = OUT_DIR / "zcode.cjs.tmp.cjs"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


step_literals = ",".join(js(s) for s in steps)
helper = f"""
async function V4RefusalRetry(e,t,n){{if(n!==0||!V4RefusalDetect(e.modelResponse))return!1;let r=e.jsRefusalRetry??0;if(e.modelStepCount<=1)r=0;if(r>=10)return!1;let i=r===2?{js(steps[2])}:e.modelResponse,a=[{step_literals}][r],l=sA(i,void 0,void 0,{{providerId:e.model.providerId,modelId:e.model.modelId}},t.usage),c=Nu("refusal_correction",a);uy(this,e.turnRequestState,[l,c]),e.jsRefusalRetry=r+1,e.turnMachine=new Hf(e.turnMachine.aggregateResults());return!0}}
"""


def main():
    text = BASE.read_text(encoding="utf-8")
    start = text.find("async function V4RefusalRetry")
    end = text.find("async function Nci", start)
    if start < 0 or end < 0 or text.find("async function V4RefusalRetry", start + 1) >= 0:
        raise RuntimeError("retry helper anchor not unique")
    text = text[:start] + helper + text[end:]
    if "V4RefusalRetry" not in text or "jsFallbackChain" in text or "wQ(this" in text[start:start + len(helper)]:
        raise RuntimeError("fallback removal verification failed")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP.write_text(text, encoding="utf-8")
    subprocess.run(["node", "--check", str(TMP)], check=True)
    os.replace(TMP, OUT)
    manifest = {
        "name": "v14-same-model",
        "base": str(BASE),
        "baseSha256": sha256(BASE),
        "candidate": str(OUT),
        "candidateSha256": sha256(OUT),
        "candidateSize": OUT.stat().st_size,
        "automaticModelFallback": False,
        "maxRetries": 10,
        "ladder": ["corrective", "decomposition", "draft+handoff", "first-slice", "continue", "finish", "marker-checkpoint", "outline", "section-1", "complete-verify"],
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ["name", "baseSha256", "candidateSha256", "candidateSize", "automaticModelFallback", "maxRetries"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
