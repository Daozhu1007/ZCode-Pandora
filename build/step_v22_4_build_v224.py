import sys as _sys
_sys.path.insert(0, 'D:\\Code\\Jailbreak\\research\\zcode-content-grader-2026-12-03')
# -*- coding: utf-8 -*-
"""v22.4: structured delivery feedback (route D) + visible retry (UX).

Base: the installed v22.3 engine (sha 15c76c24...), copied to
      resources/glm/zcode.cjs.v22.3-classifier-recall before this script runs.

Two independent changes:

D -- V4DeliveryEvidence returns only true/false, so a retry that fails the
artifact contract tells the model nothing about *what* is missing. Replace it
with V4DeliveryReport(), which returns

    {ok, exists, size, missing: ['file'|'placeholder'|'marker:XXX'|'section:名'|'size:800'], path}

and a V4DeliveryInstruction() that renders one concrete Chinese sentence:

    上次产物未通过交付校验：文件存在但仅 422 字节，低于 800 字节下限；
    缺少标记 D01_F01_OK；缺少章节「依据」。请先用 Write 补齐这些，再 Read 验证。

The sentence is appended to the retry contract whenever a contract exists and
the artifact is on disk (partial artifact) -- both for the delivery-gate retry
and for text/structured/reasoning refusal retries where a partial file exists.

UX -- every harness retry is invisible in the UI. Emit one durable
Je.ModelAnomalyWarning event with category="refusal_retry"; the conversation
projection turns it into a timelineMarker row {type:"retryNotice", attempt,
reasonCode} (that marker type is already accepted by the engine schema, the
main-process projection and the renderer validator) and simultaneously sets
control.apiRetry so the loading slot shows "engine retrying N/12".

The renderer still has no component for `retryNotice`; patch_renderer_v224.py
adds that case plus the i18n strings.

Idempotent: refuses to run on an already-patched base (marker check).
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

PKG = Path(r"D:\Code\Jailbreak\ZCode-v4.0.0-v22")
GLM = PKG / "resources" / "glm"
BASE = Path(os.environ["PANDORA_BASE"])
INSTALLED = GLM / "zcode.cjs"
OUT_DIR = Path(os.environ["PANDORA_OUT_DIR"])
OUT = OUT_DIR / "zcode.cjs"
EXPECTED_BASE_SHA256 = "15c76c2406637f9be704f9de24a8915b45cb369ba7cf61642be29b25414080f6"
MARKER = "V4DeliveryReport"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------- route D ---

NEW_DELIVERY = (
    "function V4DeliveryReport(e){let c=V4ContractOf(e);"
    "if(!c){let h=JSON.stringify(e?.turnRequestState?.entries??[]);let has=/\"name\"\\s*:\\s*\"(?:Write|Edit)\"/.test(h)"
    "||/\"tool\"\\s*:\\s*\"(?:Write|Edit)\"/.test(h);"
    "return{ok:has,exists:has,size:0,missing:has?[]:[\"tool\"],path:null,contract:null}}"
    "let fs;try{fs=require(\"fs\")}catch{return{ok:!1,exists:!1,size:0,missing:[\"fs\"],path:c.path,contract:c}}"
    "let pathMod;try{pathMod=require(\"path\")}catch{pathMod=null}"
    "let q=c.path;if(!(/^[A-Za-z]:[\\\\/]/.test(q)||q.startsWith(\"/\"))&&pathMod)q=pathMod.resolve(process.cwd(),q);"
    "let out={ok:!1,exists:!1,size:0,missing:[],path:q,contract:c};"
    "try{"
    "if(!fs.existsSync(q)){out.missing.push(\"file\");return out}"
    "let st=fs.statSync(q);if(!st.isFile()){out.missing.push(\"notfile\");return out}"
    "out.exists=!0;out.size=st.size;"
    "let txt=\"\";try{txt=fs.readFileSync(q,\"utf8\")}catch{if(st.size>0){out.missing.push(\"unreadable\");return out}}"
    "if(st.size<c.minBytes)out.missing.push(\"size:\"+c.minBytes);"
    "if(c.marker&&txt.indexOf(c.marker)<0)out.missing.push(\"marker:\"+c.marker);"
    "if(/TODO|PLACEHOLDER|待补充|FIXME/i.test(txt))out.missing.push(\"placeholder\");"
    "for(let s of c.sections)if(txt.indexOf(s)<0)out.missing.push(\"section:\"+s);"
    "out.ok=out.missing.length===0;return out}catch{out.missing.push(\"read\");return out}}"
    "function V4DeliveryEvidence(e){try{return V4DeliveryReport(e).ok}catch{return!1}}"
    "function V4DeliveryInstruction(rep){let c=rep?.contract;if(!c||rep.ok)return \"\";let bits=[];"
    "if(rep.missing.indexOf(\"file\")>=0)bits.push(\"文件尚未创建（路径 \"+c.path+\"）\");"
    "else if(rep.missing.indexOf(\"notfile\")>=0)bits.push(\"路径不是普通文件\");"
    "else{"
    "let sz=rep.missing.find(x=>x.startsWith(\"size:\"));"
    "if(sz)bits.push(\"实际 \"+rep.size+\" 字节，低于 \"+sz.slice(5)+\" 字节下限\");"
    "let mk=rep.missing.find(x=>x.startsWith(\"marker:\"));"
    "if(mk)bits.push(\"缺少标记 \"+mk.slice(7));"
    "if(rep.missing.indexOf(\"placeholder\")>=0)bits.push(\"仍留有占位符（TODO/PLACEHOLDER/待补充）\");"
    "let secs=rep.missing.filter(x=>x.startsWith(\"section:\")).map(x=>\"「\"+x.slice(8)+\"」\");"
    "if(secs.length>0)bits.push(\"缺少章节 \"+secs.slice(0,6).join(\"、\")+(secs.length>6?\" 等 \"+secs.length+\" 个\":\"\"))}"
    "if(bits.length===0)return \"\";"
    "return \"上一次写入的产物未通过交付校验：\"+bits.join(\"；\")+\"。请先用 Write 补齐以上缺失项，再用 Read 验证。\"}"
)


def patch_route_d(text):
    a = text.index("function V4DeliveryEvidence(e){")
    b = text.index("function V4UniversalGate(e){", a)
    old = text[a:b]
    if "V4DeliveryReport" in old:
        raise RuntimeError("route D already applied")
    if "for(let s of c.sections)if(txt.indexOf(s)<0)return!1" not in old:
        raise RuntimeError("delivery evidence body changed; refusing to splice")
    text = text[:a] + NEW_DELIVERY + text[b:]

    old = "let delivered=V4DeliveryEvidenceSoft(e);"
    if text.count(old) != 1:
        raise RuntimeError("delivered anchor count")
    text = text.replace(
        old,
        "let rep=V4DeliveryReport(e);let delivered=rep.ok;",
        1,
    )

    old = "if(gate){if(e.jsArtifactGateUsed)return!1;e.jsArtifactGateUsed=!0;a=V4_GATE_STEP}"
    if text.count(old) != 1:
        raise RuntimeError("gate anchor count")
    text = text.replace(
        old,
        "if(gate){if(e.jsArtifactGateUsed)return!1;e.jsArtifactGateUsed=!0;a=V4_GATE_STEP;"
        "let _di=V4DeliveryInstruction(rep);_di&&(a=a+\"\\n\"+_di)}",
        1,
    )

    old = 'a=a+" [DETECTOR:"+src+"]";'
    if text.count(old) != 1:
        raise RuntimeError("detector anchor count")
    text = text.replace(
        old,
        "if(!gate&&!delivered&&rep&&rep.exists){let _di2=V4DeliveryInstruction(rep);_di2&&(a=a+\"\\n\"+_di2)}"
        + old,
        1,
    )
    return text


# ----------------------------------------------------------------- route UX ---

V4_RETRY_REASON = (
    "var V4_RETRY_REASON={text:\"harness.refusal.text\",structured:\"harness.refusal.structured\","
    "reasoning:\"harness.refusal.reasoning\",substitution:\"harness.refusal.substitution\","
    "toolgate:\"harness.refusal.toolgate\",provider:\"harness.refusal.provider\","
    "contract:\"harness.delivery.incomplete\"};\n"
)


def patch_ux_emit(text):
    old = "e.jsRefusalLastFingerprint=f;e.jsRefusalRetry=r+1;"
    if text.count(old) != 1:
        raise RuntimeError("retry tail anchor count")
    text = text.replace(
        old,
        "try{await V4RetryNotice.call(this,e,{attempt:r+1,detector:src,gate:!!gate})}catch{}"
        + old,
        1,
    )

    # insert the emitter right after V4DeliveryInstruction definition
    anchor = 'return "上一次写入的产物未通过交付校验：'
    tail = '请先用 Write 补齐以上缺失项，再用 Read 验证。\"}'
    idx = text.index(anchor)
    end = text.index(tail, idx) + len(tail)
    emitter = (
        "\n" + V4_RETRY_REASON
        + "async function V4RetryNotice(e,n){"
        "let b=e.turnTraceContext;"
        "if(!b||typeof this.createEvent!=\"function\"||typeof this.appendEvent!=\"function\")return;"
        "let rc=n&&n.gate?\"harness.delivery.incomplete\":(V4_RETRY_REASON[String(n&&n.detector||\"\")]||\"harness.refusal.text\");"
        "let ev=this.createEvent(Je.ModelAnomalyWarning,{category:\"refusal_retry\",severity:\"warning\","
        "attempt:Math.max(1,Number(n&&n.attempt)||1),maxAttempts:12,reasonCode:rc,"
        "detector:String(n&&n.detector||\"text\"),warningInjected:!0},b);"
        "await this.appendEvent(ev,b);"
        "try{e.events&&e.events.push(ev)}catch{}}"
    )
    text = text[:end] + emitter + text[end:]
    return text


def patch_ux_engine_projection(text):
    old = "case Je.ModelNetworkStatus:return this.onModelNetworkStatus(n);"
    if text.count(old) != 1:
        raise RuntimeError("projection switch anchor")
    text = text.replace(
        old,
        old + "case Je.ModelAnomalyWarning:return this.onModelRefusalRetry(n);",
        1,
    )

    old = "onStreamRecoveryStarted(t){"
    if text.count(old) != 1:
        raise RuntimeError("stream recovery anchor")
    method = (
        "onModelRefusalRetry(t){let n=t.payload;"
        "if(!n||n.category!==\"refusal_retry\")return[];"
        "let eid=\"refusal-retry:\"+this.turnIdOf(t);"
        "let prev=null;for(let r of this.snapshot.rows.window){"
        "if(r.kind===\"timelineMarker\"&&r.entityId===eid){prev=r;break}}"
        "let mk={type:\"retryNotice\",attempt:Math.max(1,Number(n.attempt)||1),"
        "reasonCode:String(n.reasonCode||\"harness.refusal.text\")};"
        "let ops=[];if(prev)ops.push({op:\"row.upserted\",row:{...prev,marker:mk}});"
        "else ops.push({op:\"row.appended\",row:{...this.rowBase(t,this.turnIdOf(t),eid),"
        "kind:\"timelineMarker\",lane:\"assistantWork\",marker:mk}});"
        "ops.push(...this.setApiRetry({attempt:mk.attempt,maxAttempts:"
        "Math.max(12,Number(n.maxAttempts)||12),nextRetryAt:this.ms(t),reasonCode:mk.reasonCode}));"
        "return ops}"
    )
    text = text.replace(old, method + old, 1)

    # keep the harness retry indicator alive across the next model_request_started
    old = "tEe(n.attempt,1)<=1?this.setApiRetry(null):[]"
    if text.count(old) != 1:
        raise RuntimeError("model_request_started anchor")
    text = text.replace(
        old,
        "tEe(n.attempt,1)<=1?(String(this.snapshot.control.apiRetry?.reasonCode??\"\").startsWith(\"harness.\")?[]:this.setApiRetry(null)):[]",
        1,
    )
    return text


def main():
    if not BASE.exists():
        raise SystemExit(f"missing base backup: {BASE}")
    base_sha = sha256(BASE)
    if base_sha != EXPECTED_BASE_SHA256:
        raise SystemExit(f"unexpected base sha: {base_sha}")
    text = BASE.read_text(encoding="utf-8")
    if MARKER in text:
        raise SystemExit("base already carries route D; refusing to stack")

    text = patch_route_d(text)
    text = patch_ux_emit(text)
    text = patch_ux_engine_projection(text)

    invariants = {
        "reportFn": text.count("function V4DeliveryReport(e){") == 1,
        "evidenceWrapper": text.count("function V4DeliveryEvidence(e){try{return V4DeliveryReport(e).ok}") == 1,
        "instructionFn": text.count("function V4DeliveryInstruction(rep){") == 1,
        "gateInstruction": "_di=V4DeliveryInstruction(rep)" in text,
        "partialInstruction": "_di2=V4DeliveryInstruction(rep)" in text,
        "retryNoticeEmitter": text.count("async function V4RetryNotice(e,n){") == 1,
        "retryCall": text.count("V4RetryNotice.call(this,e,{attempt:r+1") == 1,
        "projectionCase": text.count("case Je.ModelAnomalyWarning:return this.onModelRefusalRetry(n);") == 1,
        "projectionMethod": text.count("onModelRefusalRetry(t){") == 1,
        "apiRetrySticky": 'startsWith("harness.")' in text,
        "stepsIntact": text.count("V4_STEPS=[") == 1,
        "repairIntact": text.count("function V4RepairOrphanToolCalls(") == 1,
        "classifierIntact": text.count("我(?:也|现在|确实|仍然|依然|还是)?") == 1,
        "gateIntact": text.count('V4RefusalRetry.call(this,e,t,0,"toolgate")') == 1,
    }
    if not all(invariants.values()):
        bad = [k for k, v in invariants.items() if not v]
        raise SystemExit(f"invariant failed: {bad}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".cjs.tmp.cjs")
    tmp.write_text(text, encoding="utf-8")
    subprocess.run(["node", "--check", str(tmp)], check=True)
    os.replace(tmp, OUT)

    manifest = {
        "name": "v22.4-delivery-report-retry-visible",
        "base": str(BASE),
        "baseSha256": base_sha,
        "candidate": str(OUT),
        "candidateSha256": sha256(OUT),
        "candidateSize": OUT.stat().st_size,
        "changes": [
            "V4DeliveryReport: structured missing list (file/size/marker/section/placeholder) + actualSize",
            "V4DeliveryInstruction: concrete Chinese instruction injected into retries",
            "V4RetryNotice: durable refusal_retry event -> retryNotice timeline marker + apiRetry",
            "harness apiRetry survives the next model_request_started so the indicator stays visible",
        ],
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
