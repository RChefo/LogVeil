# Visual and interaction review

[Full comparison gallery](gallery.html) · [Viewport measurements](screens/measurements.json) · [Three design studies](concepts.html)

These are original Chrome renders of the local rc.1 site at the start of the review, after local fonts and Wasm loaded. Full-page captures extend below the viewport. The gallery's overview row uses top-aligned previews. Select any image for the complete page. The delivered source retains the same layout, typography, colors and identity. The only UI edits are skip-control keyboard behavior, provisional license wording, an unpublished-build warning and the historical benchmark label.

![Overview at three sizes](screens/comparison.png)

| Surface | Desktop 1440 × 960 | Tablet 820 × 1180 | Mobile 390 × 844 |
| --- | --- | --- | --- |
| Overview | [desktop](screens/desktop-home.png) | [tablet](screens/tablet-home.png) | [mobile](screens/mobile-home.png) |
| Playground | [desktop](screens/desktop-playground.png) | [tablet](screens/tablet-playground.png) | [mobile](screens/mobile-playground.png) |
| Rules open | [desktop](screens/desktop-rules.png) | [tablet](screens/tablet-rules.png) | [mobile](screens/mobile-rules.png) |
| Documentation | [desktop](screens/desktop-docs.png) | [tablet](screens/tablet-docs.png) | [mobile](screens/mobile-docs.png) |
| Benchmarks | [desktop](screens/desktop-benchmarks.png) | [tablet](screens/tablet-benchmarks.png) | [mobile](screens/mobile-benchmarks.png) |

## Keep

- The dark ink, paper background and folded line illustration make the homepage recognizable. The italic serif line adds contrast to the compact sans headings. The dark example gives immediate evidence of how the policy treats fields.
- Aligned input and output, local processing status, action counts and change highlighting support inspection. The editor clears stale results on invalid input and disables copy and download. Reusable examples demonstrate strict mode and Arabic data.
- Short transform and color transitions support state changes. The reduced-motion media rule suppresses movement. The site needs no looping illustration or panel animation.
- The source-build quick start, path rules and privacy limits are valuable reference pages. The historical benchmark caveat should stay visible.

## Findings and proposed changes

| Priority | Observation | Proposed acceptance check after approval |
| --- | --- | --- |
| 1 | The homepage reaches 1,876 px desktop, 2,574 px tablet and 2,485 px phone. At 820 px the navigation collapses and the illustration moves between intro and example. The heading remains 84 px versus 86 px on desktop. | Try a shallower tablet illustration or compact side placement. At 820 px show at least one changed field in the first viewport. Preserve the existing brand study until the name is settled. |
| 1 | The playground is 1,053, 1,402 and 1,576 px high respectively. Stacked editors push the result and error context away from the input on small screens. The rules panel adds more distance. | Test a persistent Input / Output switch with changed count and an announced error summary. Keep the last editor selection, caret and scroll position in volatile state. Leave downloads disabled for failed input. |
| 1 | The original skip link could be bypassed with plain Tab on WebKit. | The revised button is the first Tab stop and Enter moves focus into main. Confirm with VoiceOver and NVDA before release. Review editor escape behavior, access at 200% zoom and touch target spacing on physical devices. |
| 2 | Some mobile topic links and profile buttons measured under 44 CSS px high. This is an ergonomic observation, not a conformance finding. | Expand touch areas where adjacent controls compete. Keep visible focus and the active topic when the menu closes. |
| 2 | At 390 px, the 42 px docs title and navigation take space from the initial command. Long code needs local scrolling. Browser docs still foreground Rust and Node. | Add a source-only language switch, a CPython path and a “first successful output” check. Test wrapping or local scrolling without truncating copy text. |
| 2 | Highlighting is useful but color alone can make a changed value hard to locate. Removal leaves no value to highlight. | Add next-change navigation and screen-reader feedback for changes and removals. Never surface removed content in hover text or diagnostics. |
| 3 | Local timings fluctuate with the JavaScript runtime. The site still illustrates archived benchmarks. | After approval, label per-call engine time separately from benchmark medians and include workload size, dispersion and a method link. |

The automated matrix covers four routes, two themes, reduced motion on accessibility runs, horizontal overflow at 320 / 390 / 768 / 900 / 1280 px, keyboard navigation, clipboard and download actions, local-only behavior and failure handling. The capture sizes add independent layout evidence. Browser automation does not replace usability studies, physical-device testing or a manual assistive-technology audit.

## Directions for owner review

![Three standalone studies](screens/concepts.png)

**A · Field notes** preserves the strongest current details and reduces the distance to a real event. **B · Output first** prioritizes the result and alternate mobile views for frequent users. **C · Documentation first** emphasizes installation and language choice. My recommendation is A for the home page, a prototype of B's small-screen interaction and C's onboarding sequence for documentation. These are static proposals only. No preferred name or concept has been applied.
