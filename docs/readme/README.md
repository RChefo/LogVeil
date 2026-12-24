# LogVeil in use

[Open LogVeil](https://rchefo.github.io/LogVeil/) · [Install RC4](../../INSTALL.md) · [Back to the project](../../README.md)

The website captures below come from GitHub Pages. All events are synthetic. The browser frames are presentation artwork.

[![LogVeil homepage and live API request output in light mode](home.webp)](https://rchefo.github.io/LogVeil/)

## Follow one event

[Open the playground](https://rchefo.github.io/LogVeil/#/playground). Start in standard mode. LogVeil masks the email, replaces the token and leaves the status and duration alone. The JSON stays in the browser.

[![Side-by-side login event in the playground with two changed fields](comparison.webp)](https://rchefo.github.io/LogVeil/#/playground)

Switch to **Strict**, open **Rules** and add a field rule to remove `name`. Notice how the same event now has no user name or visible email domain. Inspect [the initial playground](playground.webp) or [the standard output without motion](profiles.webp).

![LogVeil rule editor with a remove action for name and strict mode for email and token](rules.webp)

## Explore policies and measurements

[Fields and paths](https://rchefo.github.io/LogVeil/#/docs/rules) explains how to address an array element, choose a profile and supply a custom rule.

[![Light mode documentation for fields and paths with an array selector](guide.webp)](https://rchefo.github.io/LogVeil/#/docs/rules)

[Switch the dataset](https://rchefo.github.io/LogVeil/#/benchmarks) to compare flat and nested records. Read the [method and controls](../phase6/PERFORMANCE.md) before using a number in a performance estimate.

[![Benchmark explorer comparing RC3 and RC4 on flat JSON](measurements.webp)](https://rchefo.github.io/LogVeil/#/benchmarks)

## Editors

The [signed RC4 VSIX](../../extensions/vscode/README.md) ran in isolated Windows profiles. Both comparisons show the same ten NDJSON events. Look for the email, token and session ID on lines 2, 5 and 9. Whitespace changes can also appear in the diff.

**Visual Studio Code 1.151.1**

![VS Code showing a LogVeil diff with three redactions and seven unchanged events](vscode.webp)

**Chefo IDE 1.5.0-beta.9**

![Chefo IDE showing the same three replacements and processing statistics](chefo.webp)

These results cover the specific builds shown. Comparison intentionally displays the original. Use synthetic records when sharing captures.

## Reproduce the checks

The [Rust coverage sample](rust-coverage.json) comes from the signed RC4 source archive on Windows x64. Install the LLVM tools component and cargo-llvm-cov 0.9.4 with Rust 1.94.1. Run the recorded command from a clean extract. The sample counts only the files listed. Native SDKs, other languages and examples have separate tests.

The [profile animation](profiles.gif) uses the signed RC4 WebAssembly module. It renders the returned objects for standard, strict and custom mode. The custom policy replaces `token` and removes `email`. Playback pauses for reading. It does not illustrate processing speed.
