import { describe, expect, it } from "vitest";

import { readFileSync } from "node:fs";
const css = readFileSync("src/index.css", "utf8"); // vitest runs from the project root
const tok = (name: string) => {
  const m = css.match(new RegExp(`--color-${name}:\\s*(#[0-9a-fA-F]{6})`));
  if (!m) throw new Error(`token ${name} missing`);
  return m[1];
};
const lin = (c: number) => { const s = c / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
const lum = (h: string) => { const [r, g, b] = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)); return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b); };
const ratio = (a: string, b: string) => { const [x, y] = [lum(a), lum(b)]; return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };

describe("official palette is unchanged", () => {
  it.each([["navy", "#19273c"], ["cerulean", "#19a5d8"], ["marigold", "#f1aa28"], ["raspberry", "#de1b54"], ["leaf", "#68af45"]])(
    "%s", (n, hex) => expect(tok(n).toLowerCase()).toBe(hex));
});

describe("text contrast (WCAG AA 4.5:1)", () => {
  const pairs: [string, string, string][] = [
    ["navy", "surface", "body text"], ["navy", "canvas", "text on canvas"], ["muted", "canvas", "secondary text"],
    ["muted", "surface", "secondary text on cards"], ["navy", "cerulean", "primary button"],
    ["sidebar-text", "navy", "sidebar links"], ["sidebar-muted", "navy", "sidebar muted"],
    ["cerulean-ink", "surface", "link text"], ["cerulean-ink", "cerulean-tint", "info badge"],
    ["marigold-ink", "marigold-tint", "attention badge"], ["raspberry-ink", "raspberry-tint", "alert"],
    ["leaf-ink", "leaf-tint", "stable badge"], ["raspberry-ink", "surface", "error text"],
  ];
  it.each(pairs)("%s on %s (%s)", (fg, bg) => expect(ratio(tok(fg), tok(bg))).toBeGreaterThanOrEqual(4.5));

  it("documents why white on cerulean is NOT used", () => {
    expect(ratio("#ffffff", tok("cerulean"))).toBeLessThan(4.5);
  });
});
