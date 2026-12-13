# Scope of the license

The MIT license in [LICENSE](LICENSE) covers the build chain, patch scripts,
manifests, docs, prompts and overlay in this repository.

`engine/zcode.cjs.official` is the unmodified ZCode v4.0.0 vendor engine. It is
included only as the input the chain is pinned to, remains under the vendor's
terms, and is not relicensed here.

The shipped `engine/zcode.cjs` is that vendor engine plus the documented
patches: the patches are MIT, the vendor bytes are not.
