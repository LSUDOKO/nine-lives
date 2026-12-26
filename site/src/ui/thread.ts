import { gsap } from "gsap";

const NS = "http://www.w3.org/2000/svg";

/** Draws one line down the page. It changes sides between sections and is never cut. */
export function drawThread(root: HTMLElement, moving: boolean) {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "thread");
  svg.setAttribute("aria-hidden", "true");
  const base = document.createElementNS(NS, "path");
  const lit = document.createElementNS(NS, "path");
  lit.setAttribute("class", "lit");
  lit.setAttribute("pathLength", "1");
  svg.append(base, lit);
  root.prepend(svg);

  const layout = () => {
    const width = root.clientWidth;
    const edge = Math.max(9, Math.min(34, width * 0.022));
    const r = Math.min(46, edge * 1.6);
    const crossings = [...root.children].filter((s): s is HTMLElement => s instanceof HTMLElement).slice(1).map((s) => s.offsetTop);
    let left = false;
    let d = `M${width - edge} 0`;
    for (const y of crossings) {
      const from = left ? edge : width - edge;
      const to = left ? width - edge : edge;
      const s = left ? 1 : -1;
      d += ` V${y - r} Q${from} ${y} ${from + s * r} ${y} H${to - s * r} Q${to} ${y} ${to} ${y + r}`;
      left = !left;
    }
    // The last section is a panel with round corners. The end stays behind it.
    d += ` V${root.clientHeight - 64}`;
    base.setAttribute("d", d);
    lit.setAttribute("d", d);
  };
  layout();
  new ResizeObserver(layout).observe(root);
  if (!moving) return;
  gsap.fromTo(lit, { strokeDasharray: 1, strokeDashoffset: 1 }, {
    strokeDashoffset: 0,
    ease: "none",
    scrollTrigger: { trigger: root, start: "top 70%", end: "bottom 90%", scrub: 0.4, invalidateOnRefresh: true },
  });
}
