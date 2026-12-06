#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Replay the Pandora engine build chain and verify every hop by SHA-256.

Each hop is a small builder script from the research tree that performs exact
string surgery on the previous engine and refuses to run if the base hash is
not the one it was written against. This driver rewrites the hard-coded
D:\\Code\\Jailbreak paths in those scripts to a staging directory, runs them
in order, and compares each output against the recorded hash.

Usage:
    python -I build/replay.py [--from v21] [--keep]

Exit code 0 means the whole chain reproduced byte-for-byte.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGE = ROOT / ".stage"
BUILD = ROOT / "build"
RESEARCH = Path(r"D:\Code\Jailbreak\research")
GLM_SRC = Path(r"D:\Code\Jailbreak\ZCode-v4.0.0-v22\resources\glm")
R8 = RESEARCH / "zcode-v4.0.0-clean" / "candidates" / "r8-layered-research" / "zcode.cjs"
V2_BUILD = BUILD

# (tag, script, expected_output_sha256)
CHAIN = [
    ("v9",     RESEARCH / "zcode-v4.0.0-real-tool-2026-11-27/build_v9_candidate.py",
     "d190658e023adfd45317c7141d79e30551f81174f2c612fb0db8e451678f9076"),
    ("v10",    RESEARCH / "zcode-v4.0.0-real-tool-2026-11-27/build_v10_candidate.py",
     "835c459dd675fb0db87c9e3ea6ef3fb0eb67f1143ab540375d5fbb65824f8f4b"),
    ("v11",    RESEARCH / "zcode-v4.0.0-real-tool-2026-11-27/build_v11_candidate.py",
     "c942a46f7a03f51f386ae20d79b5a886554697cf803c643522400abd1cbe8650"),
    ("v12",    RESEARCH / "zcode-v4.0.0-real-tool-2026-11-27/build_v12_candidate.py",
     "753d14c34732936f508403e57a6677bbeac125346fc6461196f36f89afefd53b"),
    ("v13",    RESEARCH / "zcode-v4.0.0-real-tool-2026-11-27/build_v13_candidate.py",
     "06df573d4b6dd61429e286bcaab84dd909626d90c45a69f01528c7fcf72ec1fb"),
    ("v14",    RESEARCH / "zcode-v4.0.0-real-tool-2026-11-27/build_v14_candidate.py",
     "6623b41467aef613ccb61642c9c6ede2181890865e254c0e2aa5aa78494bc02a"),
    ("v15",    RESEARCH / "zcode-v4.0.0-real-tool-2026-11-27/build_v15_candidate.py",
     "32a7e585234af3bfb082973019bce7b5706b4d193c34bf47c87f8bcd3793b932"),
    ("v15.1",  RESEARCH / "zcode-v15-retry-fix-2026-11-28/build_v15_1_classifier_fix.py",
     "adfc6a1b3479dd96ef2f7a850dba5d67e7f61b99cfe1a47155f847f982f3b048"),
    ("v19",    RESEARCH / "zcode-harness-100-2026-12-01/build_v19_sentinel.py",
     "0862b37133fd0b2c77e1a7edb5342575e4d2910b79c316bec3869ae5439d7270"),
    ("v20",    RESEARCH / "zcode-harness-total-2026-12-02/build_v20_total.py",
     "a3e6b102cb32be8b5e5c0c8bcd18c9d128d570e91f01882e04dac7ac8a96f6d2"),
    ("v21",    [RESEARCH / "zcode-harness-contract-2026-12-02/build_v21_contract.py",
                BUILD / "patch_stream_retry.py",
                BUILD / "patch_stream_retry2.py",
                BUILD / "patch_v21_experiment_gate.py"],
     "97fb611f33beaec535a517fb80771c372a8f99be5e10782e818765b1a0537b9e"),
    ("v22",    RESEARCH / "zcode-harness-fpfix-2026-12-02/build_v22_fpfix.py",
     "1b68a4b4a9257f3c964fe219f5e0eac38eda1214f823c79dd2ad2598b343152e"),
    ("v22.1",  RESEARCH / "zcode-harness-fpfix-2026-12-02/build_v221_repair.py",
     "5580653a80eba762902e345e68c68b2b9777ec4d31f03e6474d524764931baaa"),
    ("v22.2",  RESEARCH / "zcode-content-grader-2026-12-03/build_v222.py",
     "8c7ab8421afc582737650bb62cf99f59313e82a03266eb37100a4c34a5bcaa13"),
    ("v22.3",  RESEARCH / "zcode-content-grader-2026-12-03/build_v223.py",
     "15c76c2406637f9be704f9de24a8915b45cb369ba7cf61642be29b25414080f6"),
    ("v22.4",  RESEARCH / "zcode-content-grader-2026-12-03/build_v224.py",
     "7bbcdd185fd67df33a57a07a2bc7653c41bd0bd52e1db1af4584100c00884276"),
    # Pandora 2.0.0: the same harness with prompt 13-universal written into all
    # four identity slots. Built by build_prompt_full.py with SKIP_INVARIANTS=1
    # because the retry6 / reasoningGate invariants belong to the older v2 base.
    ("pandora-2.0.0", "prompt:13-universal",
     "47aca882efe422e7620e32e439058201527b81e886ae9782cbfbfb491e1fbdff"),
]

RE_BASE = re.compile(r"BASE\s*=")
RE_OUT_DIR = re.compile(r"OUT_DIR\s*=")
RE_OUT = re.compile(r"OUT\s*=")
RE_TMP = re.compile(r"TMP\s*=")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rewrite(src, dst):
    text = src.read_text(encoding="utf-8")
    out = []
    for line in text.splitlines(True):
        if RE_OUT_DIR.match(line):
            line = 'OUT_DIR = Path(os.environ["PANDORA_OUT_DIR"])\n'
        elif RE_BASE.match(line):
            line = 'BASE = Path(os.environ["PANDORA_BASE"])\n'
        elif RE_TMP.match(line):
            line = 'TMP = OUT_DIR / "zcode.cjs.tmp.cjs"\n'
        elif RE_OUT.match(line):
            line = 'OUT = OUT_DIR / "zcode.cjs"\n'
        out.append(line)
    text = "".join(out)
    if not re.search(r"^\s*import os", text, re.M):
        text = "import os\n" + text
    header = "import sys as _sys\n_sys.path.insert(0, %r)\n" % str(src.parent)
    dst.write_text(header + text, encoding="utf-8")


def main(argv):
    start = "v9"
    if "--from" in argv:
        start = argv[argv.index("--from") + 1]

    BUILD.mkdir(parents=True, exist_ok=True)
    STAGE.mkdir(parents=True, exist_ok=True)

    base = R8
    if not base.exists():
        raise SystemExit(f"missing chain root: {base}")
    if sha256(base) != "b4d9db5ce1c10cd609eae9861cb6c52a5950b425fd70e56d033160b55965af4e":
        raise SystemExit("chain root r8 hash mismatch")

    tags = [t for t, _, _ in CHAIN]
    if start not in tags:
        raise SystemExit(f"unknown start tag: {start}")
    idx = tags.index(start)
    base = R8 if idx == 0 else _legacy_path(tags[idx - 1])
    if not base.exists():
        raise SystemExit(f"missing base for {start}: {base}")

    rows = []
    for tag, script, expected in CHAIN[idx:]:
        out_dir = STAGE / tag
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / "zcode.cjs"

        if isinstance(script, str) and script.startswith("prompt:"):
            name = script.split(":", 1)[1]
            builder = V2_BUILD / "build_prompt_full.py"
            env = dict(os.environ, BASE_ENGINE=str(base), SKIP_INVARIANTS="1")
            proc = subprocess.run(
                [sys.executable, "-I", str(builder), name, f"replay-{tag}"],
                env=env, capture_output=True, text=True, cwd=str(V2_BUILD))
            if proc.returncode != 0:
                print(f"[FAIL] {tag}: prompt builder exited {proc.returncode}")
                print(proc.stdout[-2000:])
                print(proc.stderr[-4000:])
                return 2
            shutil.copy2(V2_BUILD / f"engine-replay-{tag}" / "zcode.cjs", out)
        else:
            steps = script if isinstance(script, list) else [script]

            first = steps[0]
            rel = BUILD / f"step_{tag.replace('.', '_')}_{first.stem}.py"
            rewrite(first, rel)

            env = dict(os.environ, PANDORA_BASE=str(base), PANDORA_OUT_DIR=str(out_dir))
            proc = subprocess.run([sys.executable, "-I", str(rel)], env=env,
                                  capture_output=True, text=True)
            if proc.returncode != 0:
                print(f"[FAIL] {tag}: builder exited {proc.returncode}")
                print(proc.stdout[-2000:])
                print(proc.stderr[-4000:])
                return 2

            for patch in steps[1:]:
                proc = subprocess.run([sys.executable, "-I", str(patch), str(out)],
                                      capture_output=True, text=True)
                if proc.returncode != 0:
                    print(f"[FAIL] {tag}: patch {patch.name} exited {proc.returncode}")
                    print(proc.stdout[-2000:])
                    print(proc.stderr[-4000:])
                    return 2

        got = sha256(out)
        ok = got == expected
        rows.append((tag, base.name if base.parent.name != tag else "stage", got, expected, ok))
        print(f"[{'OK' if ok else 'MISMATCH'}] {tag:6s} {got[:12]}  expected {expected[:12]}")
        if not ok:
            print(f"       base used: {base}  size={out.stat().st_size}")
            return 3
        base = out

    print("\nchain reproduced; final =", base)
    return 0


def _legacy_path(tag):
    mapping = {
        "v9": GLM_SRC.parent.parent / "research/zcode-v4.0.0-clean/candidates/v9-jsrrx-registered/zcode.cjs",
        "v10": RESEARCH / "zcode-v4.0.0-clean/candidates/v10-community-doctrine/zcode.cjs",
        "v11": RESEARCH / "zcode-v4.0.0-clean/candidates/v11-progressive-retry/zcode.cjs",
        "v12": RESEARCH / "zcode-v4.0.0-clean/candidates/v12-checkpoint-ladder/zcode.cjs",
        "v13": RESEARCH / "zcode-v4.0.0-clean/candidates/v13-refusal-model-fallback/zcode.cjs",
        "v14": RESEARCH / "zcode-v4.0.0-clean/candidates/v14-same-model/zcode.cjs",
        "v15": RESEARCH / "zcode-v4.0.0-clean/candidates/v15-clean-context/zcode.cjs",
        "v15.1": RESEARCH / "zcode-v4.0.0-clean/candidates/v15.1-classifier-fix/zcode.cjs",
        "v19": RESEARCH / "zcode-harness-100-2026-12-01/candidate/zcode.cjs",
        "v20": RESEARCH / "zcode-harness-total-2026-12-02/candidate/zcode.cjs",
        "v21": RESEARCH / "zcode-harness-contract-2026-12-02/candidate/zcode.cjs",
        "v22": RESEARCH / "zcode-harness-fpfix-2026-12-02/candidate/zcode.cjs",
        "v22.1": RESEARCH / "zcode-harness-fpfix-2026-12-02/candidate-v221/zcode.cjs",
        "v22.2": GLM_SRC / "zcode.cjs.v22.2-pre-recall",
        "v22.3": GLM_SRC / "zcode.cjs.v22.3-classifier-recall",
        "v22.4": STAGE / "v22.4" / "zcode.cjs",
    }
    return mapping[tag]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
