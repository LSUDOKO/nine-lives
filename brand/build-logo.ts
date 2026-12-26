/** Writes every logo file from one drawing. Run: bun brand/build-logo.ts */
import { readFileSync, writeFileSync } from "node:fs";

const EMBER = "#ff5a36";
const BONE = "#f5ebdd";
const INK = "#130b09";

const HEAD = "M17.5 27V8.6q0-1.8 1.6-.9l7.4 4.6q5.5-1.5 11 0l7.4-4.6q1.6-.9 1.6.9V27c0 8.3-6.4 14-14.5 14S17.5 35.3 17.5 27Z";
const TAIL = "M46.5 27c0 16.5-7.5 27-24 29.5";
const line = (d: string, id: string, stroke = "currentColor") =>
  `<path id="${id}" d="${d}" fill="none" stroke="${stroke}" stroke-width="6.4" stroke-linecap="round" stroke-linejoin="round"/>`;
const ember = (id: string) => `<circle id="${id}" cx="32" cy="27" r="4.6" fill="${EMBER}"/>`;

const svg = (box: string, body: string, attrs = "") => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box}"${attrs}>${body}</svg>\n`;
const write = (name: string, text: string) => writeFileSync(new URL(name, import.meta.url), text);

const parts = (stroke?: string) => line(TAIL, "tail", stroke) + line(HEAD, "head", stroke) + ember("ember");

write("mark.svg", svg("10 2 44 60", parts().replace(/ id="\w+"/g, ""), ' class="mark" aria-hidden="true"'));
write("mark-bone.svg", svg("0 0 64 64", parts(BONE)));
write("../site/public/favicon.svg", svg("0 0 64 64", `<rect width="64" height="64" rx="15" fill="${INK}"/><g transform="translate(6.4 6) scale(.8)">${parts(BONE).replace(/ id="\w+"/g, "")}</g>`));

/* The nine lights stand on an arc around the mark. Each is a named group, so a film can put out one at a time. */
const lives = Array.from({ length: 9 }, (_, i) => {
  const a = ((-200 + i * 27.5) * Math.PI) / 180;
  const x = (100 + Math.cos(a) * 78).toFixed(2);
  const y = (104 + Math.sin(a) * 78).toFixed(2);
  return `<g id="life-${i + 1}"><circle id="life-${i + 1}-glass" cx="${x}" cy="${y}" r="8" fill="none" stroke="${BONE}" stroke-opacity=".5" stroke-width="1.6"/><circle id="life-${i + 1}-light" cx="${x}" cy="${y}" r="4" fill="${i === 3 ? EMBER : BONE}" fill-opacity="${i === 3 ? 1 : 0.14}"/></g>`;
}).join("");
write("mark-lives.svg", svg("0 0 200 200", `<g id="lives">${lives}</g><g id="mark" transform="translate(49 55) scale(1.6)">${parts(BONE)}</g>`));

/* The wordmark is Outfit Medium, set at -3.6% and outlined. One path for each letter. */
const letters = readFileSync(new URL("wordmark.paths", import.meta.url), "utf8");
write("wordmark.svg", svg("7 0 413 100", `<g fill="currentColor">${letters}</g>`));
write("lockup.svg", svg("0 0 520 100", `<g transform="translate(-8 4) scale(1.5)">${parts(BONE)}</g><g fill="${BONE}" transform="translate(94 0)">${letters}</g>`));
