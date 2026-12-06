#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Emit manifests/chain.json + engine/SHA256SUMS from a completed replay.

Run after `python -I build/replay.py`:
    python -I build/emit_chain.py
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import replay  # noqa: E402


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rows = [{
        "tag": "r8",
        "sha256": "b4d9db5ce1c10cd609eae9861cb6c52a5950b425fd70e56d033160b55965af4e",
        "size": 15854158,
        "script": None,
        "note": "checkpoint: 4,985 bytes over the vendor engine; builder not preserved",
    }]
    for tag, script, expected in replay.CHAIN:
        out = ROOT / ".stage" / tag / "zcode.cjs"
        if not out.exists():
            raise SystemExit(f"missing replay output: {out}")
        got = sha256(out)
        if got != expected:
            raise SystemExit(f"{tag}: replay output {got} != {expected}")
        scripts = script if isinstance(script, list) else [script]
        first = scripts[0]
        if isinstance(first, str):
            script_name = f"pandora-v2/build/build_prompt_full.py ({first.split(':', 1)[1]})"
            patch_names = []
        else:
            script_name = str(first.relative_to(Path(r"D:\Code\Jailbreak\research"))
                              if str(first).startswith(r"D:\Code\Jailbreak\research")
                              else first.name)
            patch_names = [p.name for p in scripts[1:]]
        rows.append({
            "tag": tag,
            "sha256": got,
            "size": out.stat().st_size,
            "script": script_name,
            "patches": patch_names,
        })

    chain = {
        "product": "ZCode v4.0.0 Pandora 2.0.0",
        "internalBuild": "pandora-2.0.0-13-universal-economy",
        "root": "r8",
        "vendorEngine": {
            "path": "engine/zcode.cjs.official",
            "sha256": sha256(ROOT / "engine" / "zcode.cjs.official"),
            "size": (ROOT / "engine" / "zcode.cjs.official").stat().st_size,
        },
        "final": {
            "path": "engine/zcode.cjs",
            "sha256": sha256(ROOT / "engine" / "zcode.cjs"),
            "size": (ROOT / "engine" / "zcode.cjs").stat().st_size,
        },
        "hops": rows,
    }
    (ROOT / "manifests" / "chain.json").write_text(
        json.dumps(chain, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        f"{sha256(ROOT / 'engine' / 'zcode.cjs.official')}  zcode.cjs.official",
        f"{sha256(ROOT / 'engine' / 'zcode.cjs')}  zcode.cjs",
    ]
    (ROOT / "engine" / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"chain.json: {len(rows)} hops; final {chain['final']['sha256']}")


if __name__ == "__main__":
    main()
