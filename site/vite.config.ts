import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { marked } from "marked";
import { defineConfig, type Plugin } from "vite";
import { PAGES, REPO_URL, SITE_URL, type Page } from "./site.config.ts";
import { parseRuns } from "./src/data/runs.ts";

const src = (path: string) => fileURLToPath(new URL(`./src/${path}`, import.meta.url));
const read = (path: string) => readFileSync(src(path), "utf8");
const escape = (s: string) => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");

/** A logo file for use inside a page: ids go away, because a page may hold the same logo twice. The gradient keeps its own. */
const brand = (name: string, className?: string) => {
  const svg = readFileSync(new URL(`../brand/${name}.svg`, import.meta.url), "utf8").trim().replace(/ id="(?!nl-ember")[^"]+"/g, "");
  return className ? svg.replace("<svg ", `<svg class="${className}" aria-hidden="true" `) : svg;
};

const icon = (name: string) => read(`icons/${name}.svg`).trim().replace("<svg ", '<svg class="icon" aria-hidden="true" ');

function markdown(name: string): string {
  const html = marked.parse(read(`content/${name}.md`), { async: false });
  return html
    .replace(/<h2>(.*?)<\/h2>/g, (_, t: string) => `<h2 id="${t.toLowerCase().replace(/<[^>]+>/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}">${t}</h2>`)
    .replace(/<p>TODO:?\s*([\s\S]*?)<\/p>/g, '<p class="todo"><strong>To be written.</strong> $1</p>')
    .replace(/<table>/g, '<div class="table-wrap" role="region" aria-label="Table" tabindex="0"><table>')
    .replace(/<\/table>/g, "</table></div>")
    .replace(/<pre>/g, '<pre tabindex="0">');
}

function nav(page: Page): string {
  return PAGES.filter((p) => p.nav)
    .map((p) => `<a href="${p.path}"${p === page ? ' aria-current="page"' : ""}>${p.nav}</a>`)
    .join("");
}

function head(page: Page, preview: boolean): string {
  const url = SITE_URL + page.path;
  const title = escape(page.title);
  const description = escape(page.description);
  const indexed = !preview && page.path !== "/404";
  return [
    '<meta charset="utf-8" />',
    '<meta name="viewport" content="width=device-width, initial-scale=1" />',
    `<title>${title}</title>`,
    `<meta name="description" content="${description}" />`,
    indexed ? `<link rel="canonical" href="${url}" />` : '<meta name="robots" content="noindex" />',
    '<meta name="theme-color" content="#130b09" />',
    '<meta name="color-scheme" content="dark" />',
    '<meta property="og:type" content="website" />',
    '<meta property="og:site_name" content="Nine Lives" />',
    `<meta property="og:title" content="${title}" />`,
    `<meta property="og:description" content="${description}" />`,
    `<meta property="og:url" content="${url}" />`,
    `<meta property="og:image" content="${SITE_URL}/card.jpg" />`,
    '<meta property="og:image:width" content="1200" />',
    '<meta property="og:image:height" content="630" />',
    '<meta property="og:image:alt" content="A clear glass cat with an ember glowing in its chest, beside the words Nine Lives" />',
    '<meta name="twitter:card" content="summary_large_image" />',
    '<link rel="icon" href="/favicon.svg" type="image/svg+xml" />',
    '<link rel="apple-touch-icon" href="/touch.png" />',
    '<link rel="preload" href="@fonts/outfit-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin />'.replace(
      "@fonts",
      "/node_modules/@fontsource-variable/outfit/files",
    ),
  ].join("\n    ");
}

function site(preview: boolean): Plugin {
  const committed = parseRuns(JSON.parse(read("data/runs.json")));
  const wip = preview || committed.sample;
  return {
    name: "nine-lives-site",
    transformIndexHtml: {
      order: "pre",
      handler(html, ctx) {
        const page = PAGES.find((p) => ctx.filename.endsWith(`/${p.file}`));
        if (!page) throw new Error(`${ctx.filename} is not in site.config.ts`);
        const fill = (text: string): string =>
          text.replace(/<!--\s*(\w+)(?:\s+([\w-]+))?\s*-->/g, (whole, what: string, name?: string) => {
            if (what === "head") return head(page, preview);
            if (what === "links") return nav(page);
            if (what === "wip") return wip ? read("partials/wip.html") : "";
            if (what === "repo") return REPO_URL;
            if (what === "part" && name) return fill(read(`partials/${name}.html`));
            if (what === "md" && name) return markdown(name);
            if (what === "icon" && name) return icon(name);
            if (what === "mark") return brand("mark");
            if (what === "word") return brand("wordmark", "word");
            if (what === "bigword") return brand("wordmark", "big");
            return whole;
          });
        return fill(html).replaceAll("%REPO%", REPO_URL);
      },
    },
    load(id) {
      if (preview && id.endsWith("/src/data/runs.json")) {
        return JSON.stringify({ ...committed, runs: [] });
      }
      return null;
    },
    generateBundle() {
      const urls = PAGES.filter((p) => p.path !== "/404").map((p) => `<url><loc>${SITE_URL}${p.path}</loc></url>`);
      if (!preview) {
        this.emitFile({
          type: "asset",
          fileName: "sitemap.xml",
          source: `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${urls.join("")}</urlset>\n`,
        });
      }
      this.emitFile({
        type: "asset",
        fileName: "robots.txt",
        source: preview ? "User-agent: *\nDisallow: /\n" : `User-agent: *\nAllow: /\nSitemap: ${SITE_URL}/sitemap.xml\n`,
      });
    },
    handleHotUpdate({ file, server }) {
      if (/\/(partials|content)\//.test(file)) server.ws.send({ type: "full-reload" });
    },
  };
}

export default defineConfig(({ mode, command }) => ({
  plugins: [site(command === "build" && mode === "preview")],
  server: { fs: { allow: [".."] } },
  build: {
    target: "es2023",
    assetsInlineLimit: 0,
    rollupOptions: { input: PAGES.map((p) => fileURLToPath(new URL(p.file, import.meta.url))) },
  },
}));
