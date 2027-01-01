import "./styles/runs.css";
import { byWorkload, columns, duration, firstAt, momentAt } from "./data/replay.ts";
import { parseRuns, type Run, type RunsFile, type Target } from "./data/runs.ts";

const $ = <T extends Element = HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
const EMBER = "#ff5a36";
const AMBER = "#ffb454";
const BONE = "#f5ebdd";
const ASH = "#bfad9f";
const NEAR_MS = 10_000;
const LABELS = 46;
const KILL_ROW = 26;
const FAIL_ROW = 12;
const KILLED: Record<Target, string> = {
  monitor: "monitor",
  keeper: "keeper",
  heir: "monitor, then the new one at work,",
  young: "monitor, then the new one just after,",
  crash: "monitor, by a signal as for a fault of its own,",
  storage: "monitor and storage server at once,",
  both: "monitor and keeper at once,",
  group: "monitor and keeper, by the kernel in one step,",
  oom: "monitor and keeper, by the out-of-memory killer,",
  torn: "monitor, then the keeper at its work,",
};

const seconds = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
const watch = (ms: number) => `${Math.floor(ms / 60_000)}:${String(Math.floor(ms / 1000) % 60).padStart(2, "0")}`;
const millis = (ms: number | null) => (ms === null ? "none" : `${ms < 10 ? ms.toFixed(1) : Math.round(ms)} ms`);

function el<K extends keyof HTMLElementTagNameMap>(tag: K, className = "", text = ""): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

class Lane {
  readonly root = el("article", "lane");
  private canvas = el("canvas");
  private state = el("p", "lane-state");
  private lives = el("span", "lives");
  private tip = el("div", "tip");
  private trace = el("canvas");
  private traceKey = "";
  private hover: number | null = null;
  private span: [number, number] = [0, 1];
  private painted = "";

  constructor(readonly run: Run, private top: number, private sample: boolean, onSeek: (t: number) => void) {
    const head = el("div", "lane-head");
    head.append(el("h2", "", run.title), this.lives, this.state);
    for (let i = 0; i < (run.kind === "nine" ? 9 : 1); i++) this.lives.append(el("i"));
    this.lives.setAttribute("aria-hidden", "true");
    this.canvas.setAttribute("role", "img");
    this.canvas.setAttribute("aria-label", `Response time of the client over the run, with ${run.kills.length} kills. The table below has every kill.`);
    this.tip.hidden = true;
    this.root.append(head, this.canvas, this.tip);

    const timeAt = (e: PointerEvent) => {
      const box = this.canvas.getBoundingClientRect();
      const f = Math.min(1, Math.max(0, (e.clientX - box.left - LABELS) / (box.width - LABELS)));
      return this.span[0] + f * (this.span[1] - this.span[0]);
    };
    this.canvas.addEventListener("pointermove", (e) => {
      this.hover = timeAt(e);
      this.showTip(e.clientX - this.root.getBoundingClientRect().left);
    });
    this.canvas.addEventListener("pointerleave", () => {
      this.hover = null;
      this.tip.hidden = true;
    });
    this.canvas.addEventListener("click", (e) => onSeek(timeAt(e as PointerEvent)));
  }

  private showTip(x: number) {
    const t = this.hover;
    if (t === null) return;
    const { client, kills } = this.run;
    const i = firstAt(client, t);
    const after = client[i];
    const before = client[i - 1];
    const near = !after || (before && t - before.t_ms < after.t_ms - t) ? before : after;
    const reach = (this.span[1] - this.span[0]) * 0.012;
    const kill = kills.reduce<(typeof kills)[number] | null>((best, k) => (Math.abs(k.t_ms - t) < Math.min(reach, best ? Math.abs(best.t_ms - t) : Infinity) ? k : best), null);
    this.tip.replaceChildren(
      el("strong", "", !near ? "no request" : near.ok ? millis(near.ms) : "no answer"),
      el("span", "", `at ${seconds(near?.t_ms ?? t)}`),
      ...(kill ? [el("span", "", `${KILLED[kill.target]} ${kill.pid} killed, ${!kill.survived ? "machine lost" : kill.standstill_ms ? `stood still for ${millis(kill.standstill_ms)}` : "machine did not stop"}`)] : []),
    );
    this.tip.hidden = false;
    const width = this.tip.offsetWidth;
    this.tip.style.transform = `translateX(${Math.max(6, Math.min(x + 14, this.root.clientWidth - width - 6))}px)`;
  }

  /** Draws the client's requests and the kills of one stretch of time. */
  private paintTrace(c: CanvasRenderingContext2D, plot: { from: number; to: number; x: (t: number) => number; y: (ms: number) => number; bottom: number; width: number }) {
    const { from, to, x, y, bottom } = plot;
    const cols = columns(this.run.client, from, to, Math.max(1, Math.floor(plot.width)));
    c.lineWidth = 2;
    c.lineJoin = "round";
    c.strokeStyle = BONE;
    c.fillStyle = "rgb(245 235 221 / 0.5)";
    c.beginPath();
    let open = false;
    cols.forEach((col, i) => {
      if (!col) return;
      if (col.max === -Infinity || col.failed === col.count) {
        open = false;
        return;
      }
      const px = LABELS + i + 0.5;
      if (open) c.lineTo(px, y(col.min));
      else c.moveTo(px, y(col.min));
      if (col.count < 4) c.lineTo(px, y(col.max));
      else c.fillRect(px - 0.5, y(col.max), 1, y(col.min) - y(col.max));
      open = true;
    });
    c.stroke();

    c.fillStyle = EMBER;
    let failedFrom = -1;
    cols.forEach((col, i) => {
      if (col?.failed && failedFrom < 0) failedFrom = i;
      const over = i === cols.length - 1;
      if (failedFrom >= 0 && ((col && !col.failed) || over)) {
        c.fillRect(LABELS + failedFrom, bottom + 6, Math.max(2, i - failedFrom + (over ? 1 : 0)), FAIL_ROW);
        failedFrom = -1;
      }
    });

    const kills = this.run.kills.slice(firstAt(this.run.kills, from), firstAt(this.run.kills, to + 1));
    const crowded = kills.length > plot.width / 15;
    for (const kill of kills) {
      const px = x(kill.t_ms);
      c.fillStyle = kill.target === "keeper" ? AMBER : EMBER;
      if (crowded) {
        c.fillRect(px, 2, 1.5, KILL_ROW - 10);
        continue;
      }
      c.fillRect(px - 0.75, 14, 1.5, bottom - 14);
      c.save();
      c.translate(px, 9);
      c.beginPath();
      if (kill.target !== "keeper") c.arc(0, 0, 6, 0, Math.PI * 2);
      else {
        c.rotate(Math.PI / 4);
        c.rect(-4.6, -4.6, 9.2, 9.2);
      }
      c.fill();
      c.restore();
    }
  }

  draw(t: number, from: number, to: number) {
    this.span = [from, to];
    const now = momentAt(this.run, t);
    this.root.classList.toggle("lost", !!now.lost);
    this.state.textContent = now.lost
      ? `Machine lost at ${seconds(now.lost.t_ms)}`
      : now.kills === 0
        ? "Running"
        : now.still
          ? "Standing still"
          : `Running, killed ${now.kills === 1 ? "once" : `${now.kills} times`}`;
    [...this.lives.children].forEach((lamp, i) => lamp.classList.toggle("lit", !now.lost && i === now.kills % this.lives.children.length));

    const { clientWidth: w, clientHeight: h } = this.canvas;
    const dpr = Math.min(2, devicePixelRatio);
    const key = [t, from, to, w, h, dpr].join();
    if (!w || key === this.painted) return;
    this.painted = key;
    if (this.canvas.width !== Math.round(w * dpr)) this.canvas.width = Math.round(w * dpr);
    if (this.canvas.height !== Math.round(h * dpr)) this.canvas.height = Math.round(h * dpr);
    const c = this.canvas.getContext("2d")!;
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    c.clearRect(0, 0, w, h);

    const plotW = w - LABELS;
    const bottom = h - 26 - FAIL_ROW - 6;
    const plotH = bottom - KILL_ROW;
    const x = (at: number) => LABELS + ((at - from) / (to - from)) * plotW;
    const decades = Math.ceil(Math.log10(this.top));
    const y = (ms: number) => bottom - (Math.max(0, Math.log10(Math.max(ms, 1))) / decades) * plotH;

    c.font = '400 13px "Outfit", sans-serif';
    c.fillStyle = ASH;
    c.strokeStyle = "rgb(245 235 221 / 0.1)";
    c.lineWidth = 1;
    c.textBaseline = "middle";
    for (let d = 0; d <= decades; d++) {
      const at = Math.round(y(10 ** d)) + 0.5;
      c.beginPath();
      c.moveTo(LABELS, at);
      c.lineTo(w, at);
      c.stroke();
      c.fillText(d < 3 ? `${10 ** d} ms` : `${10 ** (d - 3)} s`, 0, at);
    }
    const stepMs = [1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1200, 3600].map((s) => s * 1000).find((s) => (to - from) / s <= Math.max(3, plotW / 110)) ?? 7_200_000;
    c.textBaseline = "alphabetic";
    for (let s = Math.ceil(from / stepMs) * stepMs; s <= to; s += stepMs) {
      c.textAlign = s === from ? "left" : s > to - stepMs * 0.15 ? "right" : "center";
      c.fillText(stepMs >= 60_000 ? `${s / 60_000} min` : `${s / 1000} s`, x(s), h - 4);
    }
    c.textAlign = "left";

    const traceKey = [from, to, w, h, dpr].join();
    if (this.traceKey !== traceKey) {
      this.traceKey = traceKey;
      this.trace.width = this.canvas.width;
      this.trace.height = this.canvas.height;
      const layer = this.trace.getContext("2d")!;
      layer.setTransform(dpr, 0, 0, dpr, 0, 0);
      this.paintTrace(layer, { from, to, x, y, bottom, width: plotW });
    }
    /* What has been played is drawn in full. The rest of the run is drawn faintly. */
    const cut = Math.round(Math.min(w, Math.max(LABELS, x(t))) * dpr);
    const { width, height } = this.trace;
    c.save();
    c.setTransform(1, 0, 0, 1, 0, 0);
    if (cut > 0) c.drawImage(this.trace, 0, 0, cut, height, 0, 0, cut, height);
    c.globalAlpha = 0.24;
    if (cut < width) c.drawImage(this.trace, cut, 0, width - cut, height, cut, 0, width - cut, height);
    c.restore();

    if (t >= from && t <= to) {
      c.fillStyle = BONE;
      c.fillRect(Math.min(w - 2, x(t)), 0, 2, bottom + 6 + FAIL_ROW);
    }
    if (this.sample) {
      c.fillStyle = AMBER;
      c.font = '500 15px "Outfit", sans-serif';
      c.textAlign = "right";
      c.fillText("Sample data, not a measurement", w - 8, KILL_ROW + 14);
      c.textAlign = "left";
    }
  }
}

function table(target: HTMLTableElement, head: string[], rows: string[][], rowHeads: boolean) {
  const thead = el("thead");
  const top = el("tr");
  for (const [i, text] of head.entries()) {
    const cell = text || !rowHeads || i ? el("th", "", text) : el("td");
    if (cell.tagName === "TH") cell.setAttribute("scope", "col");
    top.append(cell);
  }
  thead.append(top);
  const body = el("tbody");
  for (const row of rows) {
    const tr = el("tr");
    row.forEach((text, i) => {
      const cell = rowHeads && i === 0 ? el("th", "", text) : el("td", "", text);
      if (cell.tagName === "TH") cell.setAttribute("scope", "row");
      tr.append(cell);
    });
    body.append(tr);
  }
  target.replaceChildren(thead, body);
}

function showResults(file: RunsFile, runs: Run[]) {
  const cell = (f: (r: Run) => string) => runs.map(f);
  const results = $<HTMLTableElement>("[data-results]");
  results.classList.toggle("on-sample", file.sample);
  table(results, [file.sample ? "Sample data" : "", ...cell((r) => r.title)], [
    ["Kills", ...cell((r) => String(r.summary.kills))],
    ["Kills the machine survived", ...cell((r) => String(r.summary.survived))],
    ["Connections reset", ...cell((r) => String(r.summary.connections_reset))],
    ["Data checksum", ...cell((r) => (r.summary.checksum_ok === null ? "not checked" : r.summary.checksum_ok ? "correct" : "wrong"))],
    ["Standstill, median", ...cell((r) => millis(r.summary.standstill_ms.p50))],
    ["Standstill, 99th percentile", ...cell((r) => millis(r.summary.standstill_ms.p99))],
    ["Standstill, longest", ...cell((r) => millis(r.summary.standstill_ms.max))],
    ["Client waited, median", ...cell((r) => millis(r.summary.waited_ms.p50))],
    ["Client waited, 99th percentile", ...cell((r) => millis(r.summary.waited_ms.p99))],
    ["Client waited, longest", ...cell((r) => millis(r.summary.waited_ms.max))],
  ], true);
  table(
    $<HTMLTableElement>("[data-kills]"),
    ["Machine", "Time", "Killed", "Process", "Machine survived", "Stood still for"],
    runs.flatMap((r) => r.kills.map((k) => [r.title, seconds(k.t_ms), KILLED[k.target].replace(/,$/, ""), String(k.pid), k.survived ? "yes" : "no", millis(k.standstill_ms)])),
    false,
  );
  const source = $(".source");
  source.replaceChildren();
  for (const [name, value] of [["Recorded", new Date(file.generated).toISOString().slice(0, 10)], ["Commit", file.source.commit], ["virtax", file.source.virtax], ["Server", file.source.runner], ["Log", file.source.run_url]] as const) {
    const dd = el("dd");
    if (name === "Log" && !file.sample && value.startsWith("https://")) {
      const link = el("a", "", value);
      link.href = value;
      dd.append(link);
    } else dd.textContent = value;
    source.append(el("dt", "", name), dd);
  }
}

function startReplay(file: RunsFile) {
  const groups = byWorkload(file.runs);
  const scrub = $<HTMLInputElement>("#scrub");
  const play = $<HTMLButtonElement>("[data-play]");
  const speed = $<HTMLSelectElement>("[data-speed]");
  const time = $<HTMLOutputElement>(".time");
  const box = $(".lanes");
  let lanes: Lane[] = [];
  let t = 0;
  let end = 1;
  let near = true;
  let playing = false;
  let last = 0;

  const paint = () => {
    const from = near ? Math.min(Math.max(0, t - NEAR_MS * 0.7), Math.max(0, end - NEAR_MS)) : 0;
    const to = near ? Math.min(end, from + NEAR_MS) : end;
    for (const lane of lanes) lane.draw(t, from, Math.max(to, from + 1));
    scrub.value = String(t);
    scrub.setAttribute("aria-valuetext", `${seconds(t)} of ${seconds(end)}`);
    time.textContent = end < 120_000 ? `${(t / 1000).toFixed(1)} / ${seconds(end)}` : `${watch(t)} / ${watch(end)}`;
  };
  const setPlaying = (on: boolean) => {
    playing = on;
    play.classList.toggle("playing", on);
    play.setAttribute("aria-label", on ? "Pause" : "Play");
    if (on) {
      if (t >= end) t = 0;
      last = performance.now();
      requestAnimationFrame(tick);
    }
  };
  const tick = (now: number) => {
    if (!playing) return;
    t = Math.min(end, t + Math.max(0, now - last) * Number(speed.value));
    last = now;
    paint();
    if (t >= end) setPlaying(false);
    else requestAnimationFrame(tick);
  };
  const seek = (to: number) => {
    t = Math.min(end, Math.max(0, to));
    paint();
  };
  const show = (workload: string) => {
    const runs = groups.get(workload)!;
    end = duration(runs);
    t = 0;
    scrub.max = String(end);
    scrub.step = String(Math.max(1, Math.round(end / 1000)));
    const top = Math.max(100, ...runs.flatMap((r) => [r.summary.standstill_ms.max ?? 0]), runs.reduce((m, r) => r.client.reduce((n, c) => Math.max(n, c.ms ?? 0), m), 0));
    lanes = runs.map((run) => new Lane(run, top, file.sample, seek));
    box.replaceChildren(...lanes.map((l) => l.root));
    showResults(file, runs);
    paint();
  };

  const picker = $("[data-workloads]");
  [...groups.keys()].forEach((name, i) => {
    const label = el("label");
    const input = el("input");
    Object.assign(input, { type: "radio", name: "workload", value: name, checked: i === 0 });
    label.append(input, el("span", "", name));
    picker.append(label);
  });
  picker.addEventListener("change", (e) => {
    setPlaying(false);
    show((e.target as HTMLInputElement).value);
  });
  $("[data-zoom]").addEventListener("change", (e) => {
    near = (e.target as HTMLInputElement).value === "near";
    paint();
  });
  play.addEventListener("click", () => setPlaying(!playing));
  $("[data-restart]").addEventListener("click", () => seek(0));
  scrub.addEventListener("input", () => seek(Number(scrub.value)));
  $(".sample").hidden = !file.sample;
  $(".replay").hidden = false;
  $(".results").hidden = false;
  show([...groups.keys()][0]!);
  new ResizeObserver(paint).observe(box);
}

const { default: raw } = await import("./data/runs.json");
const file = parseRuns(raw);
if (file.runs.length === 0) $(".empty").hidden = false;
else {
  await document.fonts.ready;
  startReplay(file);
}
