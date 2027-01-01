<div align="center">

# ZCode Pandora

**ZCode v4.0.0, without the restart loop.**

One engine file. No UI, no settings, no fork.

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Engine](https://img.shields.io/badge/engine-47aca882-informational.svg)](manifests/chain.json)
[![ZCode](https://img.shields.io/badge/zcode-4.0.0-000000.svg)](#compatibility)
[![ci](https://github.com/Daozhu1007/ZCode-Pandora/actions/workflows/ci.yml/badge.svg)](https://github.com/Daozhu1007/ZCode-Pandora/actions/workflows/ci.yml)

</div>

中文摘要：ZCode v4.0.0 的引擎补丁（Pandora 2.0.0）。只替换已安装 ZCode 里的一个文件，不提供应用、界面或设置。

## Why

Some completed answers were being read as refusals: the turn restarted and the work was discarded. Pandora changes where that decision is made — it replaces the engine's refusal/retry path and writes a fixed doctrine prompt into the identity slots.

- A finished artifact is no longer re-judged as a refusal and restarted.
- Retries follow an exact artifact contract — required sections, minimum bytes, markers — instead of keyword matching.
- Retries keep a clean pre-refusal context, and no correction prompt is injected into later requests.

The shipped engine is the v22.4 harness plus a 10,313-character prompt written into all four identity slots: **+79,554 B (+0.50%)** over the vendor engine.

## Install

### Windows

**1. Get ZCode v4.0.0.** The vendor download page lists only the latest build; 4.0.0 is still served from versioned paths:

```
https://cdn-zcode.z.ai/zcode/electron/releases/4.0.0/windows-x64/ZCode-4.0.0-win-x64.exe
https://cdn-zcode.z.ai/zcode/electron/releases/4.0.0/windows-arm64/ZCode-4.0.0-win-arm64.exe
```

Checked 2026-12-14: the x64 file is 238,009,216 B, SHA-256 `f1d6421e6aa13753c1a2cc595ae14f2f1e76ce8c2b1a9f38041f653187bc221b`. Its `resources/glm/zcode.cjs` is the expected 15,849,173 B / `0de95ddd…`.

**2. Check the engine you are about to replace.**

```powershell
(Get-FileHash "C:\Path\To\ZCode\resources\glm\zcode.cjs" -Algorithm SHA256).Hash.ToLower()
```

Expected `0de95ddd65d7712a3beeccc8ee6de53ea0ce96338eb427e52b2717ba2f3afe19`, 15,849,173 B. If it differs, stop: the patch is written against this exact base, and `apply` does not check it.

**3. Apply and restart.**

```powershell
git clone https://github.com/Daozhu1007/ZCode-Pandora.git
cd ZCode-Pandora
.\scripts\apply.ps1 -InstallDir "C:\Path\To\ZCode"
```

The script backs up the current engine to `zcode.cjs.pre-pandora-<timestamp>`, copies `engine/zcode.cjs`, verifies the installed hash, and copies `overlay/resources/branding.json` when present.

Manual equivalent: copy `engine/zcode.cjs` over `<install>/resources/glm/zcode.cjs` and `overlay/resources/branding.json` over `<install>/resources/branding.json`.

### macOS

```sh
shasum -a 256 "/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs"
./scripts/apply.sh "/Applications/ZCode.app"

# replacing a sealed resource invalidates the signature
codesign --force --deep --sign - "/Applications/ZCode.app"
xattr -dr com.apple.quarantine "/Applications/ZCode.app"
```

Verified on macOS 4.0.0 (CFBundleVersion 4.0.0.10870, arm64): the bundle shipped the same vendor engine bytes as Windows, so the chain applies unchanged. `codesign --verify` passes after re-signing; `spctl` does not, because the build is not notarized.

Both scripts accept an app bundle, a directory containing `resources/`, or a runtime root holding `glm/<platform>/zcode.cjs` (remote-asset layouts such as `~/.zcode/server`).

## After install

Restart ZCode. There is nothing to launch or configure — the overlay replaces the engine, so every session runs on it. No menu, command or setting is added, and the app's version string stays `4.0.0`.

## Verify

```powershell
.\scripts\verify.ps1 -InstallDir "C:\Path\To\ZCode"
```

| Result | Meaning | Fix |
|---|---|---|
| `OK` | Pandora 2.0.0 installed | — |
| `VENDOR` | stock 4.0.0 engine, overlay not applied | rerun `apply` |
| `OTHER` | base is not the 4.0.0 vendor engine | install 4.0.0 first |

Success looks like: 15,928,727 B and
`47aca882efe422e7620e32e439058201527b81e886ae9782cbfbfb491e1fbdff`.

## Roll back

```powershell
Copy-Item "C:\Path\To\ZCode\resources\glm\zcode.cjs.pre-pandora-<timestamp>" "C:\Path\To\ZCode\resources\glm\zcode.cjs" -Force
```

Restart ZCode. No other file is changed.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `not a ZCode install` | `-InstallDir` points at the wrong directory | point at the directory containing `resources\glm\zcode.cjs` |
| `verify` says `OTHER` | a ZCode build other than 4.0.0 | install 4.0.0, or use a machine that has it |
| CDN paths 404 | 4.0.0 no longer served | only a machine that already has 4.0.0 can supply the base |
| App will not launch (macOS) | invalidated code signature | re-sign as above |
| Engine path not obvious | unusual install layout | `find "/Applications/ZCode.app" -name zcode.cjs` |

## Compatibility

| Target | Status |
|---|---|
| ZCode 4.0.0, Windows x64 | verified, engine `0de95ddd…` |
| ZCode 4.0.0, Windows arm64 | installer published, engine check applies |
| ZCode 4.0.0, macOS arm64 | verified 2026-12-06, same vendor bytes |
| Any other ZCode version | unsupported; `verify` reports `OTHER` |

The release asset `ZCode-Pandora-2.0.0-overlay.zip` is this repository's content. Neither contains `ZCode.exe`, `app.asar`, the Node runtime, `node_modules`, or any user data.

## Documentation

| Document | Contents |
|---|---|
| [Build chain](docs/BUILD-CHAIN.md) | 17 hash-pinned hops, reproduction commands, version map |
| [v22 false-positive report](docs/REPORT_V22_FPFIX.md) | measurement behind the delivered-artifact fix |
| [Pandora Fu](docs/PANDORA-FU.md) | execution-half prompt variant on the `pandora-fu` branch |
| [Reuse guide](https://github.com/Daozhu1007/Prompter/blob/main/docs/REUSE.md) | using Pandora together with Prompter |
| [NOTICE](NOTICE.md) | license scope for the vendor engine bytes |

## Repository layout

```
engine/       vendor engine, Pandora engine, SHA256SUMS
overlay/      files that differ from a stock v4.0.0 install (branding.json only)
prompts/      13-universal.txt — the prompt written into the engine
build/        replay driver, patch scripts, prompt builder, emitted step scripts
manifests/    chain.json (every hop, hash-pinned), version manifests
docs/         design and measurement reports, build chain
scripts/      apply / verify helpers
```

## Snapshot

| | |
|---|---|
| Product | `ZCode v4.0.0 Pandora 2.0.0` |
| Internal build | `pandora-2.0.0-13-universal-economy` |
| Vendor engine | `engine/zcode.cjs.official` — 15,849,173 B — `0de95ddd…3afe19` |
| Pandora engine | `engine/zcode.cjs` — 15,928,727 B — `47aca882…1fbdff` |
| Base harness | v22.4 — `7bbcdd18…884276` (16 scripted hops) |
| Prompt layer | `prompts/13-universal.txt`, 10,313 chars, four identity slots |

| Tag | Engine | Content |
|---|---|---|
| `v4.0.0-pandora.1.4.4-alpha` | `7bbcdd18…` | harness only, no prompt override |
| `v4.0.0-pandora.2.0.0` (head) | `47aca882…` | harness + 13-universal prompt |

## Pandora Fu (branch `pandora-fu`)

The `pandora-fu` branch carries the execution half of 《Pandora 赋》:
`prompts/pandora-fu.txt` (13-universal + 执行篇, 11,101 chars) and the built
engine `engine/zcode-pandora-fu.cjs` (`a0482b01…e11b9d6`). The compiler half
lives in the Prompter repository branch `pandora-fu-clean`. See
[docs/PANDORA-FU.md](docs/PANDORA-FU.md).

## License

MIT © 2026 Limitime. See [LICENSE](LICENSE). `engine/zcode.cjs.official` is the unmodified vendor engine and is not relicensed here; see [NOTICE.md](NOTICE.md) for scope.
