# The Nine Lives website

Five static pages, built with Vite and served by Cloudflare as static assets. Needs [Bun](https://bun.sh) and a logged-in `wrangler`.

```sh
bun install
bun run dev                 # http://localhost:5173
bun run check               # types, tests, preview build
bun run deploy:preview      # nine-lives-preview: noindex, no runs, "work in progress"
bun run deploy:production   # nine-lives
```

## To publish the real site

1. Put the recorded runs in `src/data/runs.json` with `"sample": false`. The form is described in `src/content/runs-file.md` and checked by `src/data/runs.ts`.
2. Replace each `TODO` in `src/content/*.md`.
3. Run `bun run build:production`. It stops and lists what is missing.

A production build also takes away the notice at the top of each page, and writes `sitemap.xml` and an open `robots.txt`.

## Where things are

| Path | What |
| --- | --- |
| `site.config.ts` | Routes, titles, descriptions, the public address |
| `src/content/` | Text for the docs, the limits, the journal and "Kill one yourself" |
| `src/rig/` | The picture of the open server. `states.ts` has the words and numbers of each state, and `rig.ts` plays them |
| `src/art/` | Pictures. `rig-*.avif` are one photograph in seven states of its lights, made with OpenAI's image generation through the Codex CLI. `film-*.mp4` are the recordings of `../docs/media`, converted |
| `src/data/` | The runs: types, checks, replay, release gate |
| `../brand/` | Logo, colours, type. The site imports `tokens.css` from there |

`scripts/make-sample.ts` writes invented runs for development.

GSAP is used under its [standard licence](https://gsap.com/standard-license), Phosphor icons under MIT, the typefaces under the SIL Open Font License.
