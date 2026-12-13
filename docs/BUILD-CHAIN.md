# Build chain

Reference material for reproducing `engine/zcode.cjs`. For installing the
engine, see the [README](../README.md).

## The chain

The chain starts at the `r8` checkpoint and runs 17 scripted hops into the 2.0.0
engine. Every builder refuses to run if its input hash is not the one it was
written against, and `build/replay.py` hashes the output of every hop.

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

## Two hops worth explaining

**v21** is three edits: `build_v21_contract.py` emits the ungated contract engine
(`b1df139a`), then `patch_stream_retry.py`, `patch_stream_retry2.py` and
`patch_v21_experiment_gate.py` add the stream-boundary retry and the
`V4ExperimentMode` gates, landing on the shipped `97fb611f`.

**2.0.0** is `build/build_prompt_full.py 13-universal …` with
`BASE_ENGINE=engine/zcode.cjs` (v22.4) and `SKIP_INVARIANTS=1`: the `retry6` and
`reasoningGate` invariants belong to the older `engine-v2` base and do not hold
on v22.4, so the builder runs with the invariant pass disabled on purpose.

## Known gap

`r8` itself (`b4d9db5c`, +4,985 B over the vendor engine) has no preserved
builder. It is hash-pinned as the chain root in `manifests/chain.json`.
Everything from `r8` to the release engine is scripted and verified, but the
chain cannot start from the vendor bytes alone.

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
