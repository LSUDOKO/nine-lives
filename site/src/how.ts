import "./styles/how.css";
import { gsap } from "gsap";

const $ = <T extends Element = HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
const moving = !matchMedia("(prefers-reduced-motion: reduce)").matches;
const NS = "http://www.w3.org/2000/svg";

type Part = { name: string; does: string; after: string };

const PARTS: Record<string, Part> = {
  monitor: {
    name: "Monitor",
    does: "One process for each machine. Its threads drive the processors and the devices.",
    after: "Gone, with every thread. What its devices were told would be gone too, without the journal.",
  },
  keeper: {
    name: "Keeper",
    does: "Sleeps on the monitor's pidfd. It has the monitor's memory and descriptors, but it is a process of its own. It costs one stack.",
    after: "Awake. The signal ended the monitor's threads and did not touch it.",
  },
  journal: {
    name: "Journal",
    does: "Holds what the devices were told: ring addresses, features, interrupt vectors, the PCI window.",
    after: "Stays. Each part of it is as it was before the last write, or as it is after it.",
  },
  storage: {
    name: "Storage server",
    does: "virtax's own process for the disks. It marks requests in flight in a region that it shares with the monitor.",
    after: "Stays. The marks say which requests the machine still waits for.",
  },
  worker: {
    name: "Worker",
    does: "virtax's process that starts the machines of one server and talks to their monitors over a socket.",
    after: "Stays. It connects to the same socket and finds the same machine behind it.",
  },
  kvm: {
    name: "Processors",
    does: "KVM holds the registers, the interrupt controllers and the clock. It answers the address space that made the machine, and no other.",
    after: "Stay as long as somebody has the descriptors. The keeper has them, and it has the address space.",
  },
  memory: {
    name: "Memory",
    does: "virtax's kernel module holds the machine's memory under a name.",
    after: "Stays. The new monitor asks for it by the same name.",
  },
  net: {
    name: "Packets",
    does: "The tap device queues packets between the machine and the network.",
    after: "Stay in the tap's queues, because the keeper has the descriptors.",
  },
};

function map() {
  const root = $(".map");
  const fact = $(".fact");
  const say = $("[data-map-say]");
  const kill = $<HTMLButtonElement>("[data-map-kill]");
  const parts = [...document.querySelectorAll<HTMLButtonElement>("[data-part]")];
  let chosen = "monitor";

  const row = (term: string, text: string) => {
    const box = document.createElement("div");
    const dt = document.createElement("dt");
    const dd = document.createElement("dd");
    dt.textContent = term;
    dd.textContent = text;
    box.append(dt, dd);
    return box;
  };
  const show = () => {
    const part = PARTS[chosen]!;
    const title = document.createElement("h3");
    const list = document.createElement("dl");
    title.textContent = part.name;
    list.append(row("While the machine runs", part.does), row("After the kill", part.after));
    fact.replaceChildren(title, list);
    for (const p of parts) p.setAttribute("aria-pressed", String(p.dataset.part === chosen));
  };
  for (const p of parts) {
    p.addEventListener("click", () => {
      chosen = p.dataset.part!;
      show();
    });
  }
  kill.addEventListener("click", () => {
    const dead = root.classList.toggle("dead");
    kill.setAttribute("aria-pressed", String(dead));
    kill.querySelector("b")!.textContent = dead ? "Start it again" : "Kill the monitor";
    $('[data-part="keeper"] span').textContent = dead ? "awake" : "asleep";
    say.textContent = dead ? "Only the monitor is gone. Everything else is still there." : "Everything runs. Choose a part to see who holds it.";
    chosen = dead ? "keeper" : "monitor";
    show();
  });
  show();
}

const LANES = { monitor: "Monitor", journal: "Journal", keeper: "Keeper", kvm: "KVM", memory: "Memory", next: "New" } as const;

function sequence() {
  const steps = [...document.querySelectorAll<HTMLElement>(".protocol li")];
  const names = Object.keys(LANES);
  const gap = 128;
  const row = 62;
  const top = 58;
  const width = gap * (names.length - 1) + 110;
  const height = top + row * steps.length + 24;
  const x = (lane: string) => 55 + names.indexOf(lane) * gap;
  const node = <K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number>) => {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
    return e;
  };

  const svg = node("svg", { viewBox: `0 0 ${width} ${height}` });
  const killAt = top + row * 1.5;
  const bornAt = top + row * 5.5;
  for (const [lane, label] of Object.entries(LANES)) {
    const text = node("text", { x: x(lane), y: 24 });
    text.textContent = label;
    svg.append(text, node("line", { class: "life", x1: x(lane), x2: x(lane), y1: top - 16, y2: height }));
    const alive = lane === "monitor" ? [top - 16, killAt] : lane === "next" ? [bornAt, height] : [top - 16, height];
    svg.append(node("line", { class: "life alive", x1: x(lane), x2: x(lane), y1: alive[0]!, y2: alive[1]! }));
  }
  const marks = steps.map((step, i) => {
    const y = top + row * (i + 0.5);
    const from = x(step.dataset.from!);
    const to = x(step.dataset.to!);
    const g = node("g", { class: "step" });
    if ("end" in step.dataset) {
      g.classList.add("kill");
      g.append(node("line", { x1: from - 13, y1: y - 13, x2: from + 13, y2: y + 13 }), node("line", { x1: from + 13, y1: y - 13, x2: from - 13, y2: y + 13 }));
    } else if (from === to) {
      g.append(node("circle", { class: "dot", cx: from, cy: y, r: 12 }));
    } else {
      const s = Math.sign(to - from);
      const end = to - s * 7;
      g.append(node("path", { d: `M${from} ${y} H${end} M${end - s * 11} ${y - 9} L${end} ${y} L${end - s * 11} ${y + 9}`, pathLength: 1 }), node("circle", { class: "dot", cx: from, cy: y, r: 6 }));
    }
    svg.append(g);
    return g;
  });
  $(".sequence").append(svg);

  let shown = -1;
  const go = (at: number) => {
    if (at === shown) return;
    shown = at;
    steps.forEach((s, i) => s.classList.toggle("on", i === at));
    marks.forEach((m, i) => {
      m.classList.toggle("on", i === at);
      m.classList.toggle("past", i < at);
    });
    const arrow = marks[at]?.querySelector("path");
    if (arrow && moving) gsap.fromTo(arrow, { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.6, ease: "power2.out", clearProps: "strokeDasharray,strokeDashoffset" });
  };
  steps[0]!.parentElement!.classList.add("stepping");
  go(0);
  const line = matchMedia("(max-width: 800px)").matches ? "-62% 0px -37% 0px" : "-42% 0px -57% 0px";
  const seen = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) go(steps.indexOf(e.target as HTMLElement));
  }, { rootMargin: line });
  for (const s of steps) seen.observe(s);
}

/** Two pages and one number: shows that a write that is cut off never becomes the page in use. */
function pages() {
  const root = $("[data-pages]");
  const page = [...root.querySelectorAll<HTMLElement>(".page")];
  const number = root.querySelector("output")!;
  const say = root.querySelector<HTMLElement>(".pages-say")!;
  const text = ["write 1", ""];
  let writes = 1;
  let inUse = 0;
  let busy = false;
  const name = (i: number) => (i === 0 ? "Page A" : "Page B");
  const paint = () =>
    page.forEach((p, i) => {
      p.classList.toggle("in-use", i === inUse);
      p.querySelector("em")!.textContent = text[i] || "empty";
    });
  gsap.set(page[0]!.querySelector(".fill"), { scaleY: 1 });
  paint();

  const write = (cut: boolean) => {
    if (busy) return;
    busy = true;
    const spare = 1 - inUse;
    const fill = page[spare]!.querySelector(".fill");
    text[spare] = `write ${++writes}`;
    paint();
    say.textContent = `${name(spare)} is being written. ${name(inUse)} is still in use.`;
    const time = moving ? 0.9 : 0;
    gsap.timeline({ onComplete: () => { busy = false; } })
      .fromTo(fill, { scaleY: 0 }, { scaleY: cut ? 0.55 : 1, duration: cut ? time * 0.55 : time, ease: "none" })
      .call(() => {
        if (cut) {
          text[spare] = "cut off";
          say.textContent = `The monitor died in the middle. The number did not change, so the keeper reads ${name(inUse)}, which is whole.`;
        } else {
          inUse = spare;
          number.textContent = String(writes);
          say.textContent = `The number changed in one store. ${name(inUse)} is in use.`;
        }
        paint();
      });
  };
  root.querySelector("[data-write]")!.addEventListener("click", () => write(false));
  root.querySelector("[data-tear]")!.addEventListener("click", () => write(true));
}

map();
sequence();
pages();
