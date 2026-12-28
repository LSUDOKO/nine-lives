#!/usr/bin/env python3
"""Draws the figures of the paper and of the deck from the committed runs, and builds the paper.

    python3 docs/paper/build.py          figures (fig/*.svg, fig/*.pdf, fig/dark/*.png) and the paper
    python3 docs/paper/build.py figures  the figures alone

It needs rsvg-convert and, for the paper, tectonic. The deck is built by deck.js.
"""
import collections, html, json, pathlib, statistics, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RUN = ROOT / "evidence/2026-12-28-moved"
FONT, MONO = "Outfit", "JetBrains Mono"

# The four series colours of each theme pass the dataviz validator on that theme's surface.
LIGHT = dict(paper="#ffffff", panel="#f8f1ea", ink="#1b1210", muted="#6f5f57", soft="#a8988e", rule="#d8cdc4",
             accent="#e2431f", accent_tint="#fdebe5", second="#a86f00", second_tint="#fbf0d6", link="#257de0",
             series=["#e2431f", "#257de0", "#b8860b", "#6a4ce2"])
DARK = dict(paper="#130b09", panel="#211512", ink="#f5ebdd", muted="#bfad9f", soft="#8a766b", rule="#4a3029",
            accent="#ff5a36", accent_tint="#3a1710", second="#ffb454", second_tint="#38270f", link="#6cb0f5",
            series=["#ff5a36", "#4f9bea", "#cf9020", "#9c86f2"])
P = LIGHT


# --- The pieces every figure is made of ----------------------------------------------------------

def esc(s):
    return html.escape(str(s), quote=False)


def text(x, y, s, size=12, fill=None, anchor="start", weight=400, mono=False, more=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{MONO if mono else FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or P["ink"]}" text-anchor="{anchor}" {more}>{esc(s)}</text>')


def box(x, y, w, h, name, sub=(), kind="plain", rx=6):
    stroke, fill, dash = dict(plain=(P["ink"], P["paper"], ""), focal=(P["accent"], P["accent_tint"], ""),
                              second=(P["second"], P["second_tint"], ""), kernel=(P["muted"], P["paper"], ""),
                              ghost=(P["muted"], P["paper"], ' stroke-dasharray="5 4"'))[kind]
    sub = [sub] if isinstance(sub, str) else list(sub)
    tall = 13 + 13 * len(sub)
    top = y + h / 2 - tall / 2 + 11
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.3"{dash}/>'
    out += text(x + w / 2, top, name, 13, anchor="middle", weight=600)
    for n, line in enumerate(sub):
        out += text(x + w / 2, top + 15 + 13 * n, line, 10, P["muted"], "middle", mono=True)
    return out


def bend(points, r=8):
    """A path of right angles with rounded corners."""
    d = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    for before, at, after in zip(points, points[1:], points[2:]):
        def toward(a, b, far):
            long = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            return a[0] + (b[0] - a[0]) / long * far, a[1] + (b[1] - a[1]) / long * far
        far = min(r, abs(at[0] - before[0]) + abs(at[1] - before[1]), abs(after[0] - at[0]) + abs(after[1] - at[1]))
        a, b = toward(at, before, far), toward(at, after, far)
        d += f" L{a[0]:.1f} {a[1]:.1f} Q{at[0]:.1f} {at[1]:.1f} {b[0]:.1f} {b[1]:.1f}"
    return d + f" L{points[-1][0]:.1f} {points[-1][1]:.1f}"


def arrow(points, kind="muted", dash=False):
    return (f'<path d="{bend(points)}" fill="none" stroke="{P[kind]}" stroke-width="1.4" marker-end="url(#to-{kind})"'
            + (' stroke-dasharray="5 4"' if dash else "") + "/>")


def label(x, y, s, anchor="middle", fill=None):
    wide = len(s) * 6.4 + 10
    left = x - wide / 2 if anchor == "middle" else x - 5 if anchor == "start" else x - wide + 5
    return (f'<rect x="{left:.1f}" y="{y - 10}" width="{wide:.1f}" height="14" fill="{P["paper"]}"/>'
            + text(x, y, s, 10, fill or P["muted"], anchor, mono=True, more='letter-spacing=".04em"'))


def svg(name, wide, tall, title, desc, body):
    heads = "".join(f'<marker id="to-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                    f'<path d="M0 1L10 5L0 9z" fill="{P[k]}"/></marker>' for k in ("muted", "ink", "accent", "link", "second"))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{tall}" viewBox="0 0 {wide} {tall}" role="img" '
            f'aria-labelledby="{name}-title {name}-desc"><title id="{name}-title">{esc(title)}</title><desc id="{name}-desc">{esc(desc)}</desc>'
            f'<defs>{heads}</defs><rect width="{wide}" height="{tall}" fill="{P["paper"]}"/>{body}</svg>')


def swatches(items, x, y):
    out = ""
    for name, stroke, fill, dash in items:
        dashed = ' stroke-dasharray="3 2"' if dash else ""
        out += f'<rect x="{x}" y="{y - 9}" width="18" height="11" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1.2"{dashed}/>'
        out += text(x + 25, y, name, 10.5, P["muted"])
        x += 25 + len(name) * 5.6 + 22
    return out


# --- Diagrams ------------------------------------------------------------------------------------

def architecture():
    b = f'<rect x="20" y="34" width="548" height="124" rx="8" fill="none" stroke="{P["soft"]}" stroke-dasharray="5 4"/>'
    b += text(34, 52, "ONE ADDRESS SPACE, SHARED BY clone(CLONE_VM | CLONE_FILES)", 9.5, P["muted"], mono=True, more='letter-spacing=".04em"')
    b += f'<rect x="20" y="206" width="548" height="124" rx="8" fill="{P["panel"]}" stroke="{P["rule"]}"/>'
    b += arrow([(216, 106), (190, 106)]) + arrow([(396, 106), (370, 106)], dash=True)
    b += arrow([(552, 106), (660, 106)], "accent") + label(606, 93, "HANDS OVER", fill=P["accent"])
    b += arrow([(112, 158), (112, 206)]) + label(124, 186, "DESCRIPTORS", "start")
    b += arrow([(713, 144), (713, 182), (292, 182), (292, 238)]) + label(500, 173, "MAPS BY NAME")
    b += arrow([(767, 144), (767, 238)], "link") + label(757, 216, "NEW SESSION", "end", P["link"])
    b += box(36, 68, 152, 76, "Journal", ["two pages a part,", "written first"])
    b += box(216, 68, 152, 76, "Monitor", ["virtax-vmm,", "may die anywhere"])
    b += box(396, 68, 156, 76, "Keeper", ["sleeps on the", "monitor's pidfd"], "focal")
    b += box(660, 68, 160, 76, "New monitor", ["virtax-vmm, started", "after a death"], "ghost")
    b += text(34, 224, "LINUX KERNEL", 9.5, P["muted"], mono=True, more='letter-spacing=".04em"')
    b += box(36, 238, 152, 76, "KVM", ["registers, interrupt", "controllers, clock"], "kernel")
    b += box(216, 238, 152, 76, "Guest memory", ["virtax's host module", "holds it by name"], "kernel")
    b += box(396, 238, 156, 76, "Tap queues", ["packets on their way,", "vhost"], "kernel")
    b += box(660, 238, 160, 76, "Storage server", ["a process of its own:", "disks, writes in flight"])
    b += swatches([("outlives the monitor", P["accent"], P["accent_tint"], False), ("a process, or its memory", P["ink"], P["paper"], False),
                   ("held by the kernel", P["muted"], P["paper"], False), ("started after a death", P["muted"], P["paper"], True)], 20, 356)
    return svg("architecture", 840, 372, "What is left when a monitor dies",
               "The monitor, its journal and its keeper share one address space and the descriptors of KVM, guest memory and the taps. "
               "After a death the keeper hands the machine to a new monitor, which maps the memory by name and joins the storage server again.", b)


def journal():
    b = arrow([(183, 60), (183, 92), (106, 92), (106, 118)], "ink") + label(138, 78, "IN USE", fill=P["ink"])
    b += arrow([(217, 60), (217, 92), (294, 92), (294, 118)], "accent", dash=True) + label(262, 78, "ONE STORE", fill=P["accent"])
    b += box(140, 16, 120, 44, "Selector", ["one number"])
    b += box(24, 118, 164, 84, "Page A", ["rings, features, vectors", "for: cpu 0, exit 4812"])
    b += box(212, 118, 164, 84, "Page B", ["the new state", "for: cpu 0, exit 4813"], "focal")
    for n, line in enumerate(("Write the new state, and the exit it is for, to the spare page.",
                              "One store of a number puts that page in use.",
                              "Only then does the machine go on from the write.")):
        b += f'<circle cx="34" cy="{230 + 22 * n}" r="8" fill="{P["panel"]}" stroke="{P["muted"]}"/>' + text(34,  234 + 22 * n, n + 1, 10.5, anchor="middle", weight=600)
        b += text(50,  234 + 22 * n, line, 11.5)
    return svg("journal", 400, 292, "One part of the journal",
               "A part has two pages and a selector. New state is written to the spare page with the exit it is for, and one store puts it in use, "
               "so a death at any instruction leaves the part as it was or as it is.", b)


def middle():
    pill = lambda y, name, sub, kind="plain": box(20, y, 190, 52, name, sub, kind, rx=26)
    b = arrow([(115, 48), (115, 76)]) + arrow([(210, 102), (250, 102)]) + label(230, 90, "READ")
    b += arrow([(115, 128), (115, 166)]) + label(125, 151, "WRITE", "start")
    b += arrow([(210, 192), (250, 192)]) + label(230, 180, "YES") + arrow([(115, 218), (115, 256)]) + label(125, 241, "NO", "start")
    b += arrow([(210, 282), (250, 282)]) + label(230, 270, "YES") + arrow([(115, 308), (115, 346)]) + label(125, 331, "NO", "start")
    b += box(20, 14, 190, 34, "Stopped at a device access", rx=17)
    b += pill(76, "Read or write?", ["what the processor was at"]) + box(250, 76, 134, 52, "Drop it", ["it is read again"])
    b += pill(166, "In the journal?", ["this exit of this processor"], "focal") + box(250, 166, 134, 52, "Nothing", ["the device has it"])
    b += pill(256, "Crashed at this write?", ["the thread that makes it"]) + box(250, 256, 134, 52, "Leave it out", ["one write is lost"])
    b += box(20, 346, 190, 52, "Make it", ["the new monitor, once"])
    return svg("middle", 400, 412, "The access a processor stopped at",
               "A read is dropped and read again. A write that the journal has for this exit is left alone. One that it does not have is made once "
               "by the new monitor, unless the monitor crashed at that very write, in which case it is left out.", b)


def lifecycle():
    b = arrow([(210, 102), (310, 102)]) + label(260, 90, "MONITOR DIES")
    b += arrow([(500, 102), (600, 102)]) + label(550, 90, "STARTS ONE")
    b += arrow([(700, 70), (700, 34), (125, 34), (125, 70)], "accent") + label(412, 22, "CHANGES HANDS", fill=P["accent"])
    b += arrow([(667, 134), (667, 170), (437, 170), (437, 134)], dash=True) + label(552, 190, "FAILS, NEXT TRY")
    b += arrow([(373, 134), (373, 214)]) + label(363, 196, "9 SHORT LIVES", "end")
    b += arrow([(125, 134), (125, 243), (288, 243)]) + label(206, 231, "ORDER TO STOP")
    b += box(40, 70, 170, 64, "Running", ["a monitor and its keeper"])
    b += box(310, 70, 190, 64, "Held by the keeper", ["the machine stands still"], "focal")
    b += box(600, 70, 200, 64, "A new monitor builds it", ["prepare, restore"])
    b += box(288, 214, 170, 58, "The machine ends", ["as it does on stock"], "ghost")
    return svg("lifecycle", 840, 290, "A machine's states around a death",
               "A running machine is held by its keeper when the monitor dies. The keeper starts a new monitor, which builds the machine and takes it "
               "by one compare-and-swap. A monitor that fails before that is followed by another. Nine short lives in a row, or an order to stop, end the machine.", b)


# --- Charts --------------------------------------------------------------------------------------

def kills(kind):
    return json.loads((RUN / f"nine-{kind}.json").read_text())["kills"]


KINDS = (("monitor", "The monitor, by SIGKILL"), ("mixed", "One of four at random"), ("young", "Each new monitor, within 3 ms"), ("crash", "The monitor, by a fault"))
DASHES = ("", "7 3", "2 3", "9 3 2 3")


def stages():
    data = json.loads((RUN / "stages.json").read_text())
    mean = [statistics.mean(c) / 1000 for c in zip(*sorted(data["kills"], key=sum)[450:550])]
    at = [sum(mean[:n]) for n in range(6)]
    left, right, lo, hi = 132, 820, -1.6, 19.0
    x = lambda t: left + (t - lo) * (right - left) / (hi - lo)
    b = ""
    for tick in (0, 5, 10, 15):
        b += f'<path d="M{x(tick):.1f} 44V262" stroke="{P["rule"]}"/>' + text(x(tick), 280, f"{tick} ms", 10.5, P["muted"], "middle")
    lanes = dict(machine=52, keeper=106, heir=160, disk=214)
    for key, name, sub in (("machine", "The machine", ""), ("keeper", "Keeper", "in the dead monitor's memory"), ("heir", "New monitor", "a new process"), ("disk", "Its disk", "")):
        b += text(20, lanes[key] + (14 if sub else 20), name, 12.5, weight=600) + (text(20, lanes[key] + 28, sub, 9.5, P["muted"]) if sub else "")

    def bar(lane, start, end, said, fill, stroke, dash=False, under=None):
        out = (f'<rect x="{x(start):.1f}" y="{lanes[lane]}" width="{x(end) - x(start):.1f}" height="30" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1.2"'
               + (' stroke-dasharray="5 4"' if dash else "") + "/>")
        if under:
            return out + label((x(start) + x(end)) / 2, lanes[lane] + 43, under)
        return out + text((x(start) + x(end)) / 2, lanes[lane] + 19, said, 11, anchor="middle")

    b += bar("machine", lo, 0, "runs", P["panel"], P["soft"]) + bar("machine", at[5], hi, "runs", P["panel"], P["soft"])
    b += bar("machine", 0, at[5], f"stands still for {at[5]:.1f} ms", P["accent_tint"], P["accent"])
    b += bar("keeper", at[0], at[1], f"reads the machine  {mean[0]:.1f}", P["second_tint"], P["second"])
    b += bar("keeper", at[1], at[2], "", P["second_tint"], P["second"], under=f"stops what served it  {mean[1]:.1f}")
    b += bar("heir", at[2], at[3], f"starts  {mean[2]:.1f}", P["paper"], P["ink"], dash=True)
    b += bar("heir", at[3], at[4], f"prepare  {mean[3]:.1f}", P["paper"], P["ink"]) + bar("heir", at[4], at[5], f"restore  {mean[4]:.1f}", P["paper"], P["ink"])
    disk = json.loads((RUN / "nine-monitor.json").read_text())["summary"]["disk_ms"]["p50"]
    b += bar("disk", 0, disk, f"the old session ends, a new one is joined: {disk:.1f} ms in the median", P["paper"], P["muted"], dash=True)
    b += f'<path d="M{x(0):.1f} 30V262" stroke="{P["accent"]}" stroke-width="1.6"/>' + text(x(0) + 6, 38, "SIGKILL", 10, P["accent"], mono=True, more='letter-spacing=".04em"')
    b += f'<path d="M{x(at[5]):.1f} 30V200" stroke="{P["ink"]}" stroke-width="1.2" stroke-dasharray="3 3"/>' + text(x(at[5]) - 6, 38, "THE PROCESSORS RUN", 10, anchor="end", mono=True, more='letter-spacing=".04em"')
    return svg("stages", 840, 292, "Where the time of a takeover goes",
               f"Mean of the 100 middle ones of 1,000 kills: the keeper reads the machine for {mean[0]:.1f} ms and stops what served it for {mean[1]:.1f} ms, the new process starts in "
               f"{mean[2]:.1f} ms, prepares for {mean[3]:.1f} ms and restores for {mean[4]:.1f} ms. The machine stands still for {at[5]:.1f} ms.", b)


def cdf():
    b = ""
    x0 = 20
    for n, (key, name) in enumerate(KINDS):
        b += f'<path d="M{x0} 20h26" stroke="{P["series"][n]}" stroke-width="2.2"' + (f' stroke-dasharray="{DASHES[n]}"' if DASHES[n] else "") + "/>"
        b += text(x0 + 33, 24, name, 11.5)
        x0 += 33 + len(name) * 6.0 + 26
    for panel, (field, title, most, step) in enumerate((("standstill_ms", "(a)  How long the machine stood still", 100, 20), ("waited_ms", "(b)  How long the client waited for the answer that was held up", 200, 50))):
        left, right, top, bottom = 56 + panel * 420, 400 + panel * 420, 70, 262
        x = lambda v: left + v * (right - left) / most
        y = lambda share: bottom - share * (bottom - top)
        b += text(left - 36, 54, title, 12, weight=600)
        for share in (0, 0.25, 0.5, 0.75, 1):
            b += f'<path d="M{left} {y(share):.1f}H{right}" stroke="{P["rule"] if share else P["soft"]}"/>'
            b += text(left - 8, y(share) + 3.5, f"{share * 100:.0f}%", 10.5, P["muted"], "end")
        for tick in range(0, most + 1, step):
            b += text(x(tick), bottom + 16, tick, 10.5, P["muted"], "middle")
        b += text(right, bottom + 32, "milliseconds", 10.5, P["muted"], "end") + text(left - 36, bottom + 32, "share of deaths within", 10.5, P["muted"])
        for n, (key, name) in enumerate(KINDS):
            seen = sorted(k[field] for k in kills(key) if k.get(field) is not None)
            dots = [(x(0), y(0))] + [(x(min(v, most)), y((i + 1) / len(seen))) for i, v in enumerate(seen) if v <= most]
            b += (f'<polyline points="{" ".join(f"{a:.1f},{c:.1f}" for a, c in dots)}" fill="none" stroke="{P["series"][n]}" stroke-width="1.8" stroke-linejoin="round"'
                  + (f' stroke-dasharray="{DASHES[n]}"' if DASHES[n] else "") + "/>")
    return svg("cdf", 840, 300, "The standstill and the client's wait of 4,000 deaths",
               "Cumulative shares for the four kinds of death. The curves end where the axis does; the longest standstill is 361.7 ms.", b)


def places():
    run = json.loads((RUN / "points.json").read_text())
    hows = ("SIGKILL", "a bad address", "abort", "a panic")
    count = collections.Counter((d["point"], d["how"]) for d in run["deaths"] if d["reached"])
    b, y, before = swatches([(h, P["series"][n], P["series"][n], False) for n, h in enumerate(hows)], 20, 20), 36, None
    per = 7.6
    for point in run["points"]:
        group = point.split(".")[0] if point.split(".")[0] in ("exit", "heir", "disk") else "part"
        if before and group != before:
            y += 7
        before = group
        b += text(150, y + 9, point, 9.5, P["muted"], "end", mono=True)
        x = 158
        for n, how in enumerate(hows):
            wide = count[(point, how)] * per
            if wide:
                b += f'<rect x="{x:.1f}" y="{y}" width="{wide - 1.5:.1f}" height="10" rx="1.5" fill="{P["series"][n]}"/>'
                x += wide
        b += text(x + 4, y + 9, sum(count[(point, how)] for how in hows), 9.5, mono=True)
        y += 13.5
    return svg("places", 400, int(y + 8), "Deaths at each of 26 places",
               f"{sum(count.values())} deaths at 26 named places of the monitor, by SIGKILL, a bad address, abort and a panic. All were survived.", b)


def cost():
    runs = [json.loads(p.read_text())["seen"] for p in sorted((ROOT / "evidence/cost-v0.2.0").glob("*-cost.json"))]
    mean = lambda one, key: statistics.mean(v[key] for v in one)
    left, right = 150, 384
    x = lambda v: left + (v + 25) * (right - left) / 50
    b = ""
    for tick in (-20, -10, 0, 10, 20):
        b += f'<path d="M{x(tick):.1f} 10V208" stroke="{P["soft"] if tick == 0 else P["rule"]}"/>' + text(x(tick), 224, f"{tick:+d}%".replace("-", "\u2212") if tick else "stock", 10, P["muted"], "middle")
    for n, (key, name) in enumerate((("reads", "Disk reads"), ("writes", "Synced disk writes"), ("round_trips", "Network round trips"), ("counting", "Compute"), ("ready_s", "Time until ready"))):
        y = 30 + n * 40
        diffs = [(mean(r["nine"], key) / mean(r["virtax"], key) - 1) * 100 for r in runs]
        m = statistics.mean(diffs)
        b += text(16, y, name, 11.5, weight=600) + text(16, y + 14, ("mean %+.1f%%" % m).replace("+0.0", "0.0").replace("-0.0", "0.0").replace("-", "\u2212"), 10, P["muted"], mono=True)
        b += "".join(f'<circle cx="{x(d):.1f}" cy="{y + 3}" r="3.6" fill="{P["accent"]}" fill-opacity=".5" stroke="{P["paper"]}" stroke-width=".8"/>' for d in diffs)
        b += f'<path d="M{x(m):.1f} {y - 9}V{y + 15}" stroke="{P["ink"]}" stroke-width="2.2"/>'
    return svg("cost", 400, 232, "What the patch costs a machine that nobody kills",
               f"The patched monitor against stock over {len(runs)} runs of the released patches: a dot for each run and a bar for their mean, for five measures.", b)


FIGURES = dict(architecture=architecture, journal=journal, middle=middle, lifecycle=lifecycle, stages=stages, cdf=cdf, places=places, cost=cost)


def figures():
    global P
    (HERE / "fig/dark").mkdir(parents=True, exist_ok=True)
    for name, draw in FIGURES.items():
        P = LIGHT
        (HERE / f"fig/{name}.svg").write_text(draw())
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", HERE / f"fig/{name}.pdf", HERE / f"fig/{name}.svg"], check=True)
        P = DARK
        subprocess.run(["rsvg-convert", "-z", "3", "-o", HERE / f"fig/dark/{name}.png"], input=draw().encode(), check=True)
    P = LIGHT
    # The deck's cover: the glass cat, whole, on a ground of 16 by 9.
    from PIL import Image
    cat = Image.open(ROOT / "brand/art/cat.webp").convert("RGB")
    cover = cat.crop((0, 0, 1, 1024)).resize((1820, 1024))  # its left edge, drawn out to the width of a slide
    cover.paste(cat, (284, 0))
    cover.save(HERE / "fig/dark/cover.jpg", quality=88)


if __name__ == "__main__":
    figures()
    if sys.argv[1:] != ["figures"]:
        subprocess.run(["tectonic", "--outdir", HERE, HERE / "paper.tex"], check=True)
        (HERE / "paper.pdf").rename(HERE / "nine-lives.pdf")
