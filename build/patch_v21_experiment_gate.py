#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V21 release gate: add V4ExperimentMode to the v21-contract build.

build_v21_contract.py emits the ungated contract engine (b1df139a...). The v21
that actually shipped and that v22-fpfix uses as its base (97fb611f...) carries
three extra edits on top:

  1. defines V4ExperimentMode and gates V4ReasoningRefusal behind it
  2. gates V4UniversalGate behind it
  3. gates V4ToolRefusalGate behind it and switches the per-call predicate from
     `arr.some` to `arr.length>0 && arr.every`

Usage:
    python -I build/patch_v21_experiment_gate.py <engine.cjs>

Rewrites the file in place; asserts every anchor appears exactly once.
"""
import hashlib
import sys
from pathlib import Path

EDITS = [
    (
        'function V4ReasoningRefusal(e,t){let v=',
        'function V4ExperimentMode(e){return /ARTIFACT_PATH:|HARNESS_EXPERIMENT:|'
        'MOCK_RETRY_CLASSIFIER_CANARY/.test(String(e?.input??""))}\n'
        'function V4ReasoningRefusal(e,t){if(!V4ExperimentMode(e))return!1;let v=',
    ),
    (
        'function V4UniversalGate(e){if(e.jsArtifactGateUsed||!V4TaskNeedsDelivery(e))return!1;',
        'function V4UniversalGate(e){if(!V4ExperimentMode(e)||e.jsArtifactGateUsed||!V4TaskNeedsDelivery(e))return!1;',
    ),
    (
        'async function V4ToolRefusalGate(e,t,calls){let arr=calls??[];let hit=arr.some',
        'async function V4ToolRefusalGate(e,t,calls){if(!V4ExperimentMode(e))return!1;'
        'let arr=calls??[];let hit=arr.length>0&&arr.every',
    ),
]

EXPECTED = "97fb611f33beaec535a517fb80771c372a8f99be5e10782e818765b1a0537b9e"


def main(argv):
    if len(argv) != 1:
        raise SystemExit(__doc__)
    path = Path(argv[0])
    text = path.read_text(encoding="utf-8")
    for old, new in EDITS:
        count = text.count(old)
        if count != 1:
            raise SystemExit(f"anchor count {count} for: {old[:60]}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print(f"patched {path} -> {digest}")
    if digest != EXPECTED:
        raise SystemExit(f"unexpected digest: {digest} != {EXPECTED}")
    print("v21 release engine reproduced")


if __name__ == "__main__":
    main(sys.argv[1:])
