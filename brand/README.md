# Nine Lives brand

One idea: a life goes out, and the next one lights.

## Files

| File | Use |
|---|---|
| `mark.svg` | The mark, its ring in the text colour of its parent. The site inlines this one. |
| `mark-bone.svg`, `mark-ink.svg` | The mark for a dark ground, and for a light one. Its parts have ids: `ring` and `stroke`. |
| `mark-mono.svg` | The mark in one colour, for print and stamps. |
| `icon.svg`, `icon.png` | The mark on ink, square, for an avatar or an app icon. |
| `wordmark.svg` | The name, outlined. One path for each letter: `nine-1` to `nine-4`, `lives-1` to `lives-5`. |
| `lockup.svg`, `lockup-ink.svg` | Mark and name together, for a dark ground and for a light one. |
| `tokens.css` | Colours, type families, radii and easing. The site imports this file. |
| `art/` | The glass cat, awake and asleep, 1536 by 1024. |

`bun brand/build-logo.ts` writes every SVG here and the site's `favicon.svg`. Change the drawing there, not in the files.

## The mark

A geometric nine in two parts. The ring is the life that ends, and the stroke is the one that takes over. The gap between them is the standstill. The stroke is tangent to the ring at 60 degrees, and its foot is level.

Keep free space of half the ring on every side. Do not draw the mark smaller than 16 pixels high. Do not turn it, outline it, close the gap or give it a shadow. The stroke has the ember gradient, or the one colour of `mark-mono.svg`, and no other. To animate a kill, put out `stroke`, wait, then light it again.

## Colour

| Name | Value | Use |
|---|---|---|
| Ink | `#130b09` | The page |
| Char | `#211512` | Raised surfaces |
| Oxblood | `#4a150c` | One warm field for each page at most |
| Ember | `#ff5a36` | The running monitor, a kill, the main button |
| Amber | `#ffb454` | The keeper, focus, notices |
| Bone | `#f5ebdd` | Text |
| Ash | `#bfad9f` | Quiet text |
| Smoke | `#8a766b` | Lines and large marks, never body text |

Text on ember and on amber is ink, not bone. `site/test/contrast.test.ts` checks each text pair against WCAG AA.

Ember means the monitor and amber means the keeper, in the 3D scene, the diagrams and the charts.

## Type

- Outfit: interface and headings. Headings are Medium with -4% to -5% tracking.
- GFS Didot: one long sentence at a time, never a single word inside an Outfit line.
- JetBrains Mono: commands, process names, numbers in the replay.

All three have the SIL Open Font License.

## Glass

Glass has a rim that splits warm light at two ends, a highlight that follows the pointer, and no blur unless it floats over moving content. The recipe is `.glass` in `site/src/styles/glass.css`.

## Pictures

The glass cats were made with OpenAI's image generation through the Codex CLI. Their ground is almost black, so place them with `mix-blend-mode: lighten` on ink. No cartoon cats, no paper, no blue, no green, no purple.
