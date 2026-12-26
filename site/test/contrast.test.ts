import { expect, test } from "bun:test";
import { readFileSync } from "node:fs";

const css = readFileSync(new URL("../../brand/tokens.css", import.meta.url), "utf8");
const token = (name: string) => {
  const hex = css.match(new RegExp(`--${name}: (#[0-9a-f]{6})`))?.[1];
  if (!hex) throw new Error(`no colour token --${name}`);
  return hex;
};
const luminance = (hex: string) => {
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map((i) => {
    const c = Number.parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a: string, b: string) => {
  const [hi = 0, lo = 0] = [luminance(token(a)), luminance(token(b))].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

test.each([
  ["bone", "ink"],
  ["bone", "char"],
  ["bone", "oxblood"],
  ["ash", "ink"],
  ["ash", "char"],
  ["ash", "oxblood"],
  ["amber", "ink"],
  ["amber", "char"],
  ["ember", "ink"],
  ["ember", "char"],
  ["ink", "ember"],
  ["ink", "amber"],
  ["ink", "bone"],
])("%s text on %s passes AA", (text, ground) => {
  expect(contrast(text, ground)).toBeGreaterThanOrEqual(4.5);
});

test("smoke is for lines and large marks only, and passes 3:1", () => {
  expect(contrast("smoke", "ink")).toBeGreaterThanOrEqual(3);
});
