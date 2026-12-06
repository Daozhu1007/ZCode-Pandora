#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Broaden stream-boundary retry: retry any observed stream error before output commit.

Usage: python -I build/patch_stream_retry2.py <engine.cjs>
"""
import hashlib
import os
import sys
from pathlib import Path

OLD = (
    'function ESa(e){let t=c2(e.error).providerErrorCode;'
    'if((e.error?.name==="TerminalStreamChunkError"||String(e.error?.constructor?.name)==="TerminalStreamChunkError")'
    '&&!e.emittedRetryBoundaryEvent&&q_t(e.retryBudget,e.attempt,e.maxAttempts)&&e.failure.reason!==vs.Cancelled)return!0;'
    'return'
)
NEW = (
    'function ESa(e){let t=c2(e.error).providerErrorCode;'
    'if(e.streamErrorChunkObserved===!0&&!e.emittedRetryBoundaryEvent'
    '&&q_t(e.retryBudget,e.attempt,e.maxAttempts)&&e.failure.reason!==vs.Cancelled)return!0;'
    'return'
)


def main(argv):
    path = Path(argv[0])
    text = path.read_text(encoding="utf-8")
    n = text.count(OLD)
    if n != 1:
        raise SystemExit(f"{path}: anchor count {n}")
    tmp = path.with_suffix(".cjs.tmp.cjs")
    tmp.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    os.replace(tmp, path)
    print("patched", path, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main(sys.argv[1:])
