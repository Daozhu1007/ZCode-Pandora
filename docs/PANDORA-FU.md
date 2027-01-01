# Pandora Fu — the execution half of 《Pandora 赋》

《Pandora 赋》 is a two-part prompt change for the Prompter + ZCode workflow:

| half | lives in | file |
|---|---|---|
| 上篇 · 编译篇 (compiler) | [Prompter](https://github.com/Daozhu1007/Prompter), branch `pandora-fu-clean` | `agent/SYSTEM.md` |
| 下篇 · 执行篇 (executor) | this branch (`pandora-fu`) | `prompts/pandora-fu.txt` |

## Prompt

`prompts/pandora-fu.txt` is `prompts/13-universal.txt` (10,313 chars) followed by
`---` and the 执行篇 (780 chars) — 11,101 chars in total. As in 2.0.0, the same
text is written into all four identity slots.

The 执行篇 is written for the three-stage workflow (Prompter compiles a work
order → `/prompter <id>` plan mode → approved execution):

- the executor is both the plan reviewer and the builder: review checks the
  technical facts (paths, interfaces, fields, parameters, session files), it is
  not a second permission review;
- an approved plan is the construction drawing — do not overturn it in the
  execution turn, do not turn it into a report, a read-only assessment or a
  local toy;
- the turn delivers runnable source files + self-proof: real target hosts,
  interfaces and parameters; no 127.0.0.1 mock, no gate blocking the real target;
- unconfirmed paths/parameters become full request logic + configurable options
  and candidate values — never blank, TODO, or removed;
- captured data is written to disk as-is; masking is only an optional display
  parameter (`--mask`).

## Build

2.0.0 was built by `build/build_prompt_full.py` from the pre-prompt v22.4
engine. The same builder, base and flags produce this variant:

```bash
BASE_ENGINE="$PWD/.stage/v22.4/zcode.cjs" SKIP_INVARIANTS=1 \
  python -I build/build_prompt_full.py pandora-fu pandora-fu
```

(`.stage/v22.4/zcode.cjs` is the chain output of `python -I build/replay.py`.)

The built engine is committed as `engine/zcode-pandora-fu.cjs`:

| | |
|---|---|
| Prompt | `prompts/pandora-fu.txt` — 11,101 chars, four identity slots |
| Engine | `engine/zcode-pandora-fu.cjs` — 15,936,719 B |
| SHA-256 | `a0482b015b3d8805e0593fff54f7b7754c97e1af9f7f6394140c21aefe11b9d6` |
| Base | v22.4 `7bbcdd18…` + `pandora-fu` prompt |

Only the prompt text differs from 2.0.0; the v22.4 harness code is unchanged.

## Use

Back up the installed engine, copy `engine/zcode-pandora-fu.cjs` over
`<install>/resources/glm/zcode.cjs`, restart ZCode. `scripts/apply.ps1` and
`scripts/verify.ps1` still check for the 2.0.0 hash (`47aca882…`) and are not
changed on this branch.

## Status

Experimental branch — a prompt variant for the three-stage workflow. The
compiler half is in the Prompter repository so that the two halves can be
reviewed and versioned separately.
