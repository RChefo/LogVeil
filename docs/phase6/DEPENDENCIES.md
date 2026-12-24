# Release dependency review

Reviewed 24 December 2026 against the [pull request list](https://github.com/RChefo/LogVeil/pulls). No pull request was merged. The freeze keeps the tested versions.

## WebAssembly generator

The former upstream CLI install included test-server dependencies. Its locked graph contained yanked pins and Cargo identified future incompatibilities in buf_redux and multipart. The generator now calls [Bindgen](https://docs.rs/wasm-bindgen-cli-support/0.2.130/wasm_bindgen_cli_support/struct.Bindgen.html) directly from [a separate workspace](../../tools/wasm-build/Cargo.toml). This keeps the host tooling out of CLI, SDK and browser runtime dependencies. The lock has 42 external packages. The generated JS, WASM and both TypeScript declarations matched all four outputs of the 0.2.130 CLI on identical input after explicitly retaining the default module URL. Regenerate both locks together.

## Dependabot

| Pull requests | Compatibility evidence | Decision |
| --- | --- | --- |
| #1, #2 | Reviewed the pinned setup-java 6 and setup-go 7 action substitutions. Current pins already install the intended runtimes. | Defer action major upgrades to a dedicated hosted matrix. No runtime result claimed for the new actions. |
| #3–7 | Tested each Maven JAR, Boot autoconfigure, Surefire, compiler and JUnit change separately with Maven clean verify and the release CLI. All five passed locally. Earlier PR bases carry RC3 coordinates, so the tests retained RC4 parent coordinates. | Rebase before evaluating a combined Java update and the minimum Java version. |
| #8, #16 | Node 26 types passed the root type, lint and SDK checks and standalone TypeScript sample respectively. | Keep declarations aligned with the tested Node 24 baseline. |
| #9, #20 | The globals and TypeScript proposals passed isolated type checks, lint and SDK tests. | Review the next toolchain range together with TypeScript ESLint. |
| #10–15 | Closed NestJS 12.7.3 proposals superseded by the next set. | No action. |
| #17–19, #21–23 | Each separate 12.7.4 lockfile failed clean npm installation with ERESOLVE against the remaining NestJS 11 peer dependencies. | Keep the coherent 11.x set. Test all three packages together per example before a future upgrade. Never bypass peer checks. |

The advisory review used Cargo Audit on six locks, npm audit on ten lock contexts and a bulk advisory request, OSV for 19 Maven entries and pip-audit for the optional Python graph. No known findings were returned for those snapshots. Inventory regeneration resolved the two missing npm license declarations for busboy and streamsearch against their installed license files. The CycloneDX 1.6 review inventory contained 632 components including development dependencies. Use [the inventory procedure](../../CONTRIBUTING.md) on the exact release checkout and review changes before publication. This internal review cannot establish future safety or approve license terms.
