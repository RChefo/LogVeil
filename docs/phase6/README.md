# RC4 release verification

[Performance investigation](PERFORMANCE.md) · [Dependency review](DEPENDENCIES.md) · [Distribution gates](DISTRIBUTION.md) · [Read-only package probes](registry.json)

The source preview retains the bounded runtime. Use [Checks](https://github.com/RChefo/LogVeil/actions/workflows/checks.yml) with the full matrix to validate a specific revision. Its temporary unsigned packages expire after one day.

## Rendered review

The public [README](../../README.md) was inspected on GitHub at 1440 and 390 CSS pixels. Each rendering contained 72 links, eight code blocks, three tables and three loaded images. No in-page target was missing and the page had no horizontal overflow. The screenshots show the introduction and installation instructions. The dynamic badge lower on the page shows the result of the latest manual run on main.

[GitHub desktop](screens/github-desktop.png) · [GitHub mobile](screens/github-mobile.png)

The locally built site uses synthetic fixtures. Tablet documentation navigation wraps to keep all topics visible. The benchmark view displays the RC3 and RC4 data from the controlled Rust 1.100.1 build. The playground screenshot shows synthetic input and output.

[Homepage](screens/desktop.png) · [Interactive playground](screens/playground.png) · [Mobile output](screens/mobile.png) · [Tablet documentation](screens/tablet.png) · [Benchmark chart](screens/measurements.png)
