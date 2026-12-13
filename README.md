# ZCode Pandora

Archival snapshot of the Pandora harness layer for ZCode v4.0.0: **Pandora 2.0.0** (internal build `pandora-2.0.0-13-universal-economy`) plus the full build chain that reproduces it byte-for-byte from the vendor engine.

中文摘要：本仓库归档 ZCode v4.0.0 Pandora 2.0.0 的引擎与构建链。不含 Electron 运行时，不含任何会话、配置或个人数据。`engine/zcode.cjs` 由 `engine/zcode.cjs.official` 经 17 跳脚本重建得到，最终 SHA-256 与装机版本一致。

**Companion:** [Prompter](https://github.com/Daozhu1007/Prompter) is the planning layer that pairs with ZCode plan mode — it compiles a raw request into a reviewable work order. Pandora changes engine behaviour only, so the two projects are independent: either one works alone. The combined setup is documented in the [reuse guide](https://github.com/Daozhu1007/Prompter/blob/main/docs/REUSE.md).

## Snapshot

| | |
|---|---|
| Product | `ZCode v4.0.0 Pandora 2.0.0` |
| Internal build | `pandora-2.0.0-13-universal-economy` |
| Vendor engine | `engine/zcode.cjs.official` — 15,849,173 B — `0de95ddd…3afe19` |
| Pandora engine | `engine/zcode.cjs` — 15,928,727 B — `47aca882…1fbdff` |
| Base harness | v22.4 — `7bbcdd18…884276` (16 scripted hops) |
| Prompt layer | `prompts/13-universal.txt`, 10,313 chars, written into all four identity slots |
| Delta vs vendor | **+79,554 bytes** (0.50% of the engine) |

Two releases are archived in this repository:

| Tag | Engine | Content |
|---|---|---|
| `v4.0.0-pandora.1.4.4-alpha` | `7bbcdd18…` | harness only, no prompt override |
| `v4.0.0-pandora.2.0.0` (head) | `47aca882…` | harness + 13-universal prompt |

## What is in the repo

```
engine/       vendor engine, Pandora engine, SHA256SUMS
overlay/      files that differ from a stock v4.0.0 install (branding.json only)
prompts/      13-universal.txt — the prompt written into the engine
build/        replay driver, patch scripts, prompt builder, emitted step scripts
manifests/    chain.json (every hop, hash-pinned), version manifests
docs/         design and measurement reports
scripts/      apply / verify helpers
```

Not in the repo, on purpose: `ZCode.exe`, `app.asar`, `node_modules`, the Node runtime, `user-data/`, session databases, logs. Those are either vendor bytes or private state. A ready-to-run package is published as a release asset instead.

## Reproducing the engine

The chain starts at the `r8` checkpoint and runs 17 scripted hops into the 2.0.0 engine. Every builder refuses to run if its input hash is not the one it was written against, and `build/replay.py` hashes the output of every hop.

```bash
python -I build/replay.py
python -I build/emit_chain.py
```

Last run (2026-12-06):

```
[OK] v9     d190658e023a  expected d190658e023a
[OK] v10    835c459dd675  expected 835c459dd675
[OK] v11    c942a46f7a03  expected c942a46f7a03
[OK] v12    753d14c34732  expected 753d14c34732
[OK] v13    06df573d4b6d  expected 06df573d4b6d
[OK] v14    6623b41467ae  expected 6623b41467ae
[OK] v15    32a7e585234a  expected 32a7e585234a
[OK] v15.1  adfc6a1b3479  expected adfc6a1b3479
[OK] v19    0862b37133fd  expected 0862b37133fd
[OK] v20    a3e6b102cb32  expected a3e6b102cb32
[OK] v21    97fb611f33be  expected 97fb611f33be
[OK] v22    1b68a4b4a925  expected 1b68a4b4a925
[OK] v22.1  5580653a80eb  expected 5580653a80eb
[OK] v22.2  8c7ab8421afc  expected 8c7ab8421afc
[OK] v22.3  15c76c240663  expected 15c76c240663
[OK] v22.4  7bbcdd185fd6  expected 7bbcdd185fd6
[OK] pandora-2.0.0  47aca882efe4  expected 47aca882efe4
```

The v21 hop is three edits: `build_v21_contract.py` emits the ungated contract engine (`b1df139a`), then `patch_stream_retry.py`, `patch_stream_retry2.py` and `patch_v21_experiment_gate.py` add the stream-boundary retry and the `V4ExperimentMode` gates, landing on the shipped `97fb611f`.

The 2.0.0 hop is `build/build_prompt_full.py 13-universal …` with `BASE_ENGINE=engine/zcode.cjs` (v22.4) and `SKIP_INVARIANTS=1`: the `retry6` and `reasoningGate` invariants belong to the older `engine-v2` base and do not hold on v22.4, so the builder is run with the invariant pass disabled on purpose.

**Known gap:** `r8` itself (`b4d9db5c`, +4,985 B over the vendor engine) has no preserved builder. It is hash-pinned as the chain root in `manifests/chain.json`. Everything from `r8` to the release engine is scripted and verified.

## Before you start

This repository ships an **engine overlay, not an application**. The release asset (`ZCode-Pandora-2.0.0-overlay.zip`) contains the engine, branding, prompts, build chain, manifests, docs and the apply/verify scripts — no Electron runtime, no `ZCode.exe`, no `app.asar`, no user data. You need a working **ZCode v4.0.0** install first.

The patch chain is written against one exact vendor engine. Check it before applying:

```powershell
(Get-FileHash "C:\Path\To\ZCode\resources\glm\zcode.cjs" -Algorithm SHA256).Hash.ToLower()
```

```sh
shasum -a 256 "/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs"
```

Expected: `0de95ddd65d7712a3beeccc8ee6de53ea0ce96338eb427e52b2717ba2f3afe19`, 15,849,173 B.

If the hash differs, stop. `apply.ps1` / `apply.sh` verify the engine shipped in this repository, not the base you are overwriting — they will replace the file on any ZCode build, and the result is unverified. `verify.*` reports `OTHER` for such a base.

### Getting the 4.0.0 build

The vendor download page currently lists only the latest version. The 4.0.0 installers are still served from versioned CDN paths:

```
https://cdn-zcode.z.ai/zcode/electron/releases/4.0.0/windows-x64/ZCode-4.0.0-win-x64.exe
https://cdn-zcode.z.ai/zcode/electron/releases/4.0.0/windows-arm64/ZCode-4.0.0-win-arm64.exe
```

Checked 2026-12-14: the Windows x64 file is 238,009,216 B, SHA-256 `f1d6421e6aa13753c1a2cc595ae14f2f1e76ce8c2b1a9f38041f653187bc221b`. Extracting it yields `resources/glm/zcode.cjs` at 15,849,173 B with the expected `0de95ddd…` hash, so the chain applies unchanged.

If those paths stop resolving, the chain cannot be reproduced from a fresh install; a machine that already has 4.0.0 is then the only source.

## Applying to an install

Windows:

```powershell
.\scripts\apply.ps1 -InstallDir "C:\Path\To\ZCode"
```

macOS / Linux:

```sh
./scripts/apply.sh "/Applications/ZCode.app"
./scripts/apply.sh "$HOME/Applications/ZCode.app"
./scripts/apply.sh "$HOME/.zcode/server"     # remote-asset layout: glm/<platform>/zcode.cjs
```

Both take an app bundle, a directory containing `resources/`, or a runtime root holding `glm/<platform>/zcode.cjs`. They back up the current engine to `zcode.cjs.pre-pandora-<timestamp>`, copy `engine/zcode.cjs`, verify the hash, and copy `overlay/resources/branding.json` when the file exists. `verify.ps1` / `verify.sh` re-check the installed engine against `engine/SHA256SUMS`.

Manual equivalent:

```
cp engine/zcode.cjs                <resources>/glm/zcode.cjs
cp overlay/resources/branding.json <resources>/branding.json
```

If the engine path is not obvious on a given install, locate it first:

```sh
find "/Applications/ZCode.app" -name zcode.cjs
find "$HOME/.zcode/server" -name zcode.cjs
```

`verify.sh` reports three outcomes: `OK` (Pandora 2.0.0), `VENDOR` (stock v4.0.0 engine, overlay not applied) and `OTHER` (a vendor engine built from a different base than the one this chain starts from).

Verified on macOS (2026-12-06): ZCode 4.0.0 (CFBundleVersion 4.0.0.10870, arm64, `/Applications/ZCode.app`) shipped a vendor engine with exactly the same bytes as the Windows base (`0de95ddd…`), so the chain applies unchanged and the provenance covers that build too. The 4.0.0 Mac bundle has no `Contents/Resources/branding.json`, so the display name stays `ZCode` unless the file is added and the main process reads it. Replacing a sealed resource invalidates the code signature; the install was re-signed ad hoc (`codesign --force --deep --sign -`), `codesign --verify` passes, `spctl` assessment does not (not notarized).

On macOS the engine sits inside a signed app bundle. Replacing a sealed resource invalidates the signature; if the app then refuses to launch, re-sign it ad hoc:

```sh
codesign --force --deep --sign - "/Applications/ZCode.app"
xattr -dr com.apple.quarantine "/Applications/ZCode.app"
```

## After install

Restart ZCode. There is nothing to launch or configure — the overlay replaces the engine, so every session runs on it.

What changes is internal: how a turn is retried after a refusal, how tool input is judged, and what counts as a delivered artifact. No menu, command or setting is added, and the app's version string stays `4.0.0`.

Re-check the install at any time:

```powershell
.\scripts\verify.ps1 -InstallDir "C:\Path\To\ZCode"
```

Roll back by copying the backup over the engine and restarting:

```powershell
Copy-Item "C:\Path\To\ZCode\resources\glm\zcode.cjs.pre-pandora-<timestamp>" "C:\Path\To\ZCode\resources\glm\zcode.cjs" -Force
```

## Version map

| Tag | Engine SHA-256 (prefix) | Change |
|---|---|---|
| r8 | b4d9db5c | checkpoint on top of the vendor engine |
| v9 | d190658e | JS refusal/retry registration |
| v10 | 835c459d | community doctrine prompt layer |
| v11 | c942a46f | progressive retry ladder |
| v12 | 753d14c3 | checkpoint ladder |
| v13 | 06df573d | refusal → same-model fallback |
| v14 | 6623b414 | same-model everywhere |
| v15 | 32a7e585 | clean pre-refusal context |
| v15.1 | adfc6a1b | refusal classifier fix |
| v19 | 0862b371 | sentinel: scope, reasoning channel, substitution detector, provider filter |
| v20 | a3e6b102 | all-form refusal coverage |
| v21 | 97fb611f | exact artifact contract + experiment gates + stream-boundary retry |
| v22 | 1b68a4b4 | tool-gate false positives, delivered-artifact restarts |
| v22.1 | 5580653a | orphan tool-call/tool-result repair |
| v22.2 | 8c7ab842 | fix malformed tool-result emitted by the repair |
| v22.3 | 15c76c24 | classifier recall 49.7% → 72.0%, FP 0 |
| v22.4 | 7bbcdd18 | structured delivery report on retry + visible retry notice |
| pandora-2.0.0 | 47aca882 | 13-universal prompt in all four identity slots |

## License

MIT © 2026 Limitime. See [LICENSE](LICENSE).

The MIT grant covers the build chain, patch scripts, manifests, docs, prompts and overlay.
`engine/zcode.cjs.official` is the unmodified vendor engine and is not relicensed here; see [NOTICE.md](NOTICE.md) for the exact scope.
