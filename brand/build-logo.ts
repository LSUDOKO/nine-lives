/** Writes every logo file from one drawing. Run: bun brand/build-logo.ts */
import { readFileSync, writeFileSync } from "node:fs";

const BONE = "#f5ebdd";
const INK = "#130b09";

/* A geometric nine in a box of 64: a ring, and a straight stroke that is tangent to it at 60 degrees.
   The ring ends one GAP before the stroke begins. */
const [X, Y, OUTER, INNER, GAP, FOOT] = [32, 22.5, 19, 9.2, 2.4, 61];
const [dx, dy] = [-0.5, Math.sqrt(3) / 2];
/** The point `along` the stroke and `out` from the ring's centre, square to it. */
const at = (along: number, out: number) => [X + out * dy + along * dx, Y - out * dx + along * dy] as const;
const say = (p: readonly [number, number]) => p.map((v) => +v.toFixed(2)).join(" ");
const foot = (out: number) => (FOOT - at(0, out)[1]) / dy;
const side = INNER - GAP;

const RING =
  `M${say(at(-GAP, Math.sqrt(OUTER ** 2 - GAP ** 2)))}A${OUTER} ${OUTER} 0 1 0 ${say(at(Math.sqrt(OUTER ** 2 - side ** 2), side))}` +
  `L${say(at(Math.sqrt(INNER ** 2 - side ** 2), side))}A${INNER} ${INNER} 0 1 1 ${say(at(-GAP, Math.sqrt(INNER ** 2 - GAP ** 2)))}Z`;
const STROKE = `M${say(at(0, OUTER))}L${say(at(foot(OUTER), OUTER))}L${say(at(foot(INNER), INNER))}L${say(at(0, INNER))}Z`;

/* The page may hold the mark twice: this id is the one that the site keeps. */
const EMBER =
  '<linearGradient id="nl-ember" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb454"/><stop offset=".55" stop-color="#ff5a36"/><stop offset="1" stop-color="#e23a1c"/></linearGradient>';
const nine = (ring = "currentColor", stroke = "url(#nl-ember)") =>
  `${stroke.startsWith("url") ? EMBER : ""}<path id="ring" fill="${ring}" d="${RING}"/><path id="stroke" fill="${stroke}" d="${STROKE}"/>`;

const svg = (box: string, body: string, attrs = "") => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box}"${attrs}>${body}</svg>\n`;
const write = (name: string, text: string) => writeFileSync(new URL(name, import.meta.url), text);

write("mark.svg", svg("12 2 40 60", nine(), ' class="mark" aria-hidden="true"'));
write("mark-bone.svg", svg("0 0 64 64", nine(BONE)));
write("mark-ink.svg", svg("0 0 64 64", nine(INK)));
write("mark-mono.svg", svg("0 0 64 64", nine("currentColor", "currentColor")));
const tile = (round: number) => `<rect width="64" height="64" rx="${round}" fill="${INK}"/><g transform="translate(7 7.2) scale(.78)">${nine(BONE)}</g>`;
write("icon.svg", svg("0 0 64 64", tile(0)));
write("../site/public/favicon.svg", svg("0 0 64 64", tile(14)));

/* The wordmark is Outfit SemiBold, outlined. One path for each letter. */
const letters = readFileSync(new URL("wordmark.paths", import.meta.url), "utf8");
write("wordmark.svg", svg("6 0 428 100", `<g fill="currentColor">${letters}</g>`));
const lockup = (ink: string) => svg("-2 0 516 100", `<g transform="translate(-21.5 -4.4) scale(1.62)">${nine(ink)}</g><g fill="${ink}" transform="translate(78 7)">${letters}</g>`);
write("lockup.svg", lockup(BONE));
write("lockup-ink.svg", lockup(INK));
