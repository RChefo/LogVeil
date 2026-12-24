# LogVeil identity

![Three design studies](explorations.svg)

Print Room used thick redaction stripes and an editorial serif. It worked well on paper but the mark read as an E. Data Grid used a terminal palette and modular cells. Its type competed with syntax highlighting. Folded Trace won for a distinctive silhouette at small sizes and a recognizable large illustration. A single light strand follows the same path through two folds, echoing the preserved structure of a redacted record.

- Use [the lockup](wordmark.svg) on light paper. For small sizes use [the app icon](../../apps/web/public/mark.svg). Keep one stroke-width of clear space around the mark. Never stretch it.
- Use Geist for navigation and body copy, Instrument Serif italic for the second line of the headline and JetBrains Mono for code. Fonts are self-hosted. Keep the body at 16 px or more, with slightly tighter supporting controls.
- Paper #F8F9F4, ink #15241D, forest #216542, lime #C3F684. Lime highlights edits against dark backgrounds. Pair every state with text or an icon. Dark mode uses #101713 and #F1F5EE.
- Write concise, testable claims. Label synthetic examples. Show limitations next to previews. Motion follows control changes. Respect reduced motion.
- [GitHub preview](preview.png) is 1280 × 640. The [repository banner](header.png) is 1600 × 450. Regenerate both and the editor icon with `node scripts/brand.mjs` after the production build.

The first browser pass exposed dense linework and excessive empty editor space. The second reduced the line count, tightened the work area and revealed unstable offscreen gutter sizing. The third keeps line numbers on desktop and gives the complete width to JSON on narrow screens. See [original renders](../screenshots) and [Phase 3 renders](../phase3/screens).

## GitHub README

Three studies explored where to put the first useful result. A large monogram leaves room for a command, while the centered sample introduces a policy immediately. The folded trace keeps the website's voice and leaves the actual input and output together below the heading.

![Three LogVeil mastheads paired with a redaction demo, CLI example and policy selector](readme-studies.webp)

We studied the visual benchmarks in [uv](https://github.com/astral-sh/uv#readme), the short demonstrations in [Gum](https://github.com/charmbracelet/gum#readme) and the worked examples in [bat](https://github.com/sharkdp/bat#readme). The [LogVeil tour](../readme/README.md) uses the actual playground and editors with synthetic events.

The hero switches between paper and forest with the browser's color preference. At 600 pixels or less, stack the input and result to keep values readable. Reduced-motion readers get a still comparison. Keep installation commands, policy behavior and limitations available in text.

| GitHub rendering | Before | Revised |
| --- | --- | --- |
| Desktop · light | [Original](readme-before.webp) | [Folded trace and example](readme-final.webp) |
| Mobile · dark | [Original](mobile-before.webp) | [Stacked JSON](mobile-final.webp) |

These are screenshots from GitHub at 1,440 and 390 CSS pixels. Desktop captures isolate the README column. Status badges in screenshots reflect the capture date. Follow the [live workflow](https://github.com/RChefo/LogVeil/actions/workflows/checks.yml) for current results.
