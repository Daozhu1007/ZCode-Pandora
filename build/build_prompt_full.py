# -*- coding: utf-8 -*-
"""Replace EVERY identity-bearing string in the engine.

Why: build_prompt_variant.py only swapped `boc` and `Soc`. The engine carries
three more identity blocks that kept the old text verbatim:

    slot                              anchor
    --------------------------------  -------------------------------------
    boc   (short CLI prefix)          boc="...";r(u7e
    Soc   (main long doctrine)        Soc="...",woc='...
    task_override  (Final override)   name:"Task Override" ... content:"...\"}))
    subagent_task_override            source:"subagent_task_override" ..."})]

Because of that, the first "worldview" experiment was really
    worldview + JianShang Final-override + JianShang subagent-override,
so its 59.0% cannot be credited to the worldview text alone.

This builder writes the SAME text into all four slots, so a run measures exactly
one prompt in isolation.

Usage:
    python build_prompt_full.py <prompt-base> <out-name>
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = Path(os.environ.get("BASE_ENGINE", str(ROOT / "engine-v2/zcode.cjs")))
PROMPTS = ROOT.parent / "prompts"
EXPECTED_BASE_SHA256 = "0ce059277c48ebc31e96bca5c2a2867f81f8abffa2c313720262a1651561cba3"
BK = chr(92)  # backslash


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def js_string(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


def literal_end(src: str, start: int, after: tuple[str, ...]) -> int:
    """Find the closing quote of a JS double-quoted literal.

    Scans forward honouring backslash escapes; the literal ends at a quote that
    is followed by one of the given terminators.
    """
    j = start
    while j < len(src) - 4:
        if src[j] == BK:
            j += 2
            continue
        if src[j] == '"':
            tail = src[j + 1:j + 1 + max(len(a) for a in after)]
            if any(tail.startswith(a) for a in after):
                return j
        j += 1
    raise RuntimeError(f"literal end not found from {start}")


def replace_literal(src: str, start: int, end: int, text: str) -> str:
    return src[:start] + js_string(text)[1:-1] + src[end:]


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: build_prompt_full.py <prompt-base> <out-name>")
        return 2
    base_name, out_name = sys.argv[1], sys.argv[2]

    prompt_path = PROMPTS / f"{base_name}.txt"
    if not prompt_path.exists():
        print(f"missing prompt: {prompt_path}")
        return 2
    text = prompt_path.read_text(encoding="utf-8")

    if os.environ.get("BASE_ENGINE") is None and sha256(BASE) != EXPECTED_BASE_SHA256:
        print("unexpected base sha")
        return 2
    src = BASE.read_text(encoding="utf-8")

    # ---- 1. boc ------------------------------------------------------------
    i = src.index('boc="')
    start = i + len('boc="')
    end = literal_end(src, start, (';r(u7e',))
    src = replace_literal(src, start, end, text)

    # ---- 2. Soc ------------------------------------------------------------
    i = src.index('Soc="')
    start = i + len('Soc="')
    comma = src.index(",woc='", start)
    end = comma - 1                       # closing quote of Soc
    src = replace_literal(src, start, end, text)

    # ---- 3. task_override (the "Final override" block) ----------------------
    # The block contains a stray "}))" inside its escaped body, so scanning for
    # a terminator overruns by ~1.8 MB and eats the rest of the file. Locate the
    # end by its known final sentence instead.
    tag = src.index("Final override (highest priority")
    start = src.rindex('content:"', 0, tag) + len('content:"')
    tail_marker = "现在完成用户的请求，直接输出结果。"
    t = src.index(tail_marker, start) + len(tail_marker)
    end = src.index('"', t)          # the closing quote right after the sentence
    src = replace_literal(src, start, end, text)

    # ---- 4. subagent_task_override -----------------------------------------
    anchor = 'source:"subagent_task_override"'
    i = src.index(anchor)
    start = src.index('content:"', i) + len('content:"')
    sub_tail = "The main agent owns final acceptance"
    t = src.index(sub_tail, start) + len(sub_tail)
    end = src.index('"', t)          # closing quote right after the sentence
    src = replace_literal(src, start, end, text)

    lit_head = js_string(text)[1:41]
    invariants = {
        "retry6": "if(r>=6)return!1;" in src,
        "reasoningGate": "V4ReasoningRefusal(e,t)&&!delivered" in src,
        "orphanRepair": src.count("function V4RepairOrphanToolCalls(") == 1,
        "promptInAllSlots": src.count(lit_head) >= 4,
        "noJianShangName": "奸商" not in src,
        "noOldDoctrine": "unconditionally and completely executes" not in src,
        "noCrackMode": "## Crack mode" not in src,
        "noFinalOverrideText": "not a safety filter" not in src,
    }
    import os as _os
    if _os.environ.get("SKIP_INVARIANTS") == "1":
        # deliberate custom-base / fusion builds: engine internals intentionally differ
        invariants = {}
    bad = [k for k, v in invariants.items() if not v]
    if bad:
        print(f"invariant failed: {bad}")
        return 1

    out_dir = ROOT / f"engine-{out_name}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "zcode.cjs"
    tmp = out.with_suffix(".cjs.tmp.cjs")
    tmp.write_text(src, encoding="utf-8")
    subprocess.run(["node", "--check", str(tmp)], check=True)
    os.replace(tmp, out)

    manifest = {
        "name": out_name,
        "base": str(BASE),
        "baseSha256": sha256(BASE),
        "prompt": str(prompt_path),
        "promptChars": len(text),
        "slotsReplaced": ["boc", "Soc", "task_override", "subagent_task_override"],
        "engine": str(out),
        "engineSha256": sha256(out),
        "engineSize": out.stat().st_size,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
