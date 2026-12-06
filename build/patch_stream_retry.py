#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make TerminalStreamChunkError retryable at the provider-stream boundary.

Usage: python -I build/patch_stream_retry.py <engine.cjs>
"""
import hashlib
import os
import sys
from pathlib import Path

ANCHOR = 'function ESa(e){let t=c2(e.error).providerErrorCode;return'
PATCH = (
    'function ESa(e){let t=c2(e.error).providerErrorCode;'
    'if((e.error?.name==="TerminalStreamChunkError"||String(e.error?.constructor?.name)==="TerminalStreamChunkError")'
    '&&!e.emittedRetryBoundaryEvent&&q_t(e.retryBudget,e.attempt,e.maxAttempts)&&e.failure.reason!==vs.Cancelled)return!0;'
    'return'
)


def main(argv):
    path = Path(argv[0])
    text = path.read_text(encoding="utf-8")
    count = text.count(ANCHOR)
    if count != 1:
        raise SystemExit(f"{path}: anchor count {count}")
    if "TerminalStreamChunkError" in text[text.find(ANCHOR): text.find(ANCHOR) + 600]:
        print("already patched", path)
        return
    tmp = path.with_suffix(".cjs.tmp.cjs")
    tmp.write_text(text.replace(ANCHOR, PATCH, 1), encoding="utf-8")
    os.replace(tmp, path)
    print("patched", path, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main(sys.argv[1:])
