"""Draws the pictures of the README from what the runs left behind.

    uv run --no-project --with pyte,playwright python docs/media/src/make.py [NAME...]

Terminals come from the recordings and the console output in evidence/, charts from its JSON files.
Needs Google Chrome, ffmpeg, and the site's fonts (`bun install` in site/).
"""
import html, json, math, re, statistics, subprocess, sys, tempfile
from pathlib import Path

import pyte
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[3]
out = root / "docs/media"
run = root / "evidence/2027-01-01-thousand-0.1.30"
four = root / "evidence/2027-01-01-four-kills"
casts = root / "evidence/2027-01-01-recorded"
fonts = root / "site/node_modules"

CSS = f"""
@font-face {{ font-family: Outfit; font-weight: 100 900; src: url(file://{fonts}/@fontsource-variable/outfit/files/outfit-latin-wght-normal.woff2) }}
@font-face {{ font-family: Mono; font-weight: 100 800; src: url(file://{fonts}/@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2) }}
* {{ margin: 0; box-sizing: border-box }}
body {{ background: #130b09; color: #f5ebdd; font-family: Outfit; width: max-content }}
.term {{ background: #130b09; padding: 0 0 20px; width: 1020px }}
.bar {{ display: flex; align-items: center; gap: 8px; height: 40px; padding: 0 18px; background: #211512; border-bottom: 1px solid #3a2620; font-size: 14px; color: #bfad9f }}
.bar i {{ width: 11px; height: 11px; border-radius: 9px; background: #4a3029 }} .bar i:first-child {{ background: #ff5a36 }}
.bar b {{ font-weight: 500; margin-left: 10px; color: #f5ebdd }} .bar span {{ margin-left: auto; padding-left: 40px }}
pre {{ font: 400 15px/23px Mono, "DejaVu Sans Mono", monospace; font-variant-ligatures: none; padding: 16px 22px 0; color: #e6d9ca }}
pre u {{ text-decoration: none; color: #ffb454 }} pre em {{ font-style: normal; background: #ff5a36; color: #130b09 }}
svg {{ display: block; font-family: Outfit }} .m {{ font-family: Mono }}
"""


def term(body, title, note=""):
    return f'<div class="term"><div class="bar"><i></i><i></i><i></i><b>{title}</b><span>{note}</span></div><pre>{body}</pre></div>'


# --- Terminals -----------------------------------------------------------------------------------

def words(text, col, wide):
    """Breaks a line between two words where the screen ends, and changes nothing else."""
    done = []
    for bit in re.findall(r"\x1b\[[?0-9;]*[A-Za-z]|[\r\n]|[^\S\r\n]+|[^\s\x1b]+", text):
        if bit == "\r":
            col = 0
        elif bit[0] not in "\x1b\n":
            if col and not bit.isspace() and col + len(bit) > wide >= len(bit):
                done.append("\r\n")
                col = 0
            col += len(bit)
        done.append(bit)
    return "".join(done), col


def screens(name, wide=100, high=15):
    """Each picture that a recorded terminal showed, and for how many seconds."""
    events = [json.loads(line) for line in (casts / f"{name}.cast").read_text().splitlines()][1:]
    events = [e for e in events if "exit\r\n" != e[2][:6]]
    screen = pyte.Screen(wide, high)
    stream = pyte.Stream(screen)
    shown, col, tall = [], 0, 0
    for at, _, text in events:
        text, col = words(text, col, wide)
        stream.feed(text)
        tall = max([tall] + [y + 1 for y, line in enumerate(screen.display) if line.strip()])
        rows = []
        for y in range(high):
            row = ""
            for x in range(wide):
                cell = screen.buffer[y][x]
                mark = html.escape(cell.data)
                if (x, y) == (screen.cursor.x, screen.cursor.y) and not screen.cursor.hidden:
                    mark = f"<em>{mark}</em>"
                elif cell.fg == "ffaf5f":
                    mark = f"<u>{mark}</u>"
                row += mark
            rows.append(row)
        if shown and shown[-1][1] == rows:
            continue
        shown.append([at, rows])
    ends = [at for at, _ in shown[1:]] + [shown[-1][0] + 4]
    return [("\n".join(rows[:tall]), end - at) for (at, rows), end in zip(shown, ends)]


def gif(page, name, title, note):
    with tempfile.TemporaryDirectory() as folder:
        listed, held = [], 0
        for n, (body, lasts) in enumerate(screens(name)):
            held += lasts
            if held < 0.03:  # A GIF shows nothing shorter.
                continue
            shot(page, term(body, title, note), f"{folder}/{n}.png")
            listed.append(f"file '{n}.png'\nduration {held:.3f}\n")
            held = 0
        listed.append(listed[-1].split("\n")[0] + "\n")
        Path(folder, "list").write_text("".join(listed))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{folder}/list", "-fps_mode", "passthrough", "-filter_complex",
                        "[0]split[a][b];[a]palettegen=max_colors=48:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
                        str(out / f"{name}.gif")], check=True)


def console(name, pick):
    """Lines of the console output of a proof, as they are. `pick` leaves lines out, never words."""
    lines = ((four if name == "try" else run) / f"console/{name}.txt").read_text().splitlines()
    return [line for line in lines if re.search(pick, line)]


def paint(lines, wide=108):
    done = []
    for line in lines:
        line = re.sub(r"^sudo .*? python3 ", "$ sudo -E python3 ", line)
        parts, col = words(line, 0, wide)
        parts = html.escape(parts.replace("\r", ""))
        parts = re.sub(r"^ ok ", " <u>ok</u> ", parts)
        done.append(re.sub(r"^\$", "<u>$</u>", parts))
    return "\n".join(done)


# --- Charts --------------------------------------------------------------------------------------

EMBER, AMBER, BONE, ASH, LINE = "#ff5a36", "#ffb454", "#f5ebdd", "#bfad9f", "#33221d"


def text(x, y, said, size=15, fill=ASH, anchor="start", weight=400, more=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {more}>{said}</text>'


def chart(wide, tall, title, under, body):
    return (f'<svg width="{wide}" height="{tall}" viewBox="0 0 {wide} {tall}"><rect width="{wide}" height="{tall}" fill="#130b09"/>'
            + text(40, 50, title, 26, BONE, weight=600) + text(40, 78, under, 16) + body + "</svg>")


def kills():
    body, left, right = "", 96, 1130
    up = lambda ms, base: base - 170 * math.log10(ms / 5) / 2
    for n, (name, said) in enumerate((("monitor", "The monitor killed"), ("mixed", "One of four at random: the monitor, its keeper, the new monitor at its work, or just after"), ("young", "The new monitor killed within 3 ms of taking over"), ("crash", "The monitor ended by the signal of a fault: SIGSEGV, SIGBUS, SIGILL or SIGABRT"), ("group", "Monitor and keeper killed together by the kernel, with the module loaded"))):
        base = 318 + n * 252
        all_kills = json.loads((run / f"{'held' if name == 'group' else 'nine'}-{name}.json").read_text())["kills"]
        assert len(all_kills) == 1000 and all(k["survived"] for k in all_kills)
        # The machine does not stand still for a keeper's death.
        ms = {i: k["standstill_ms"] for i, k in enumerate(all_kills) if k["target"] != "keeper"}
        assert 5 < min(ms.values()) and max(ms.values()) < 500
        if len(ms) < 1000:
            said += f" ({1000 - len(ms)} kills of a keeper stopped nothing, so no dot)"
        body += text(left, base - 184, said, 17, BONE, weight=500)
        for tick in (5, 10, 50, 100, 500):
            body += f'<path d="M{left} {up(tick, base):.1f}H{right}" stroke="{LINE}"/>' + text(left - 12, up(tick, base) + 5, f"{tick} ms", 13, anchor="end")
        body += "".join(f'<circle cx="{left + (i + .5) * (right - left) / 1000:.1f}" cy="{up(v, base):.1f}" r="2.4" fill="{EMBER}" fill-opacity=".72"/>' for i, v in ms.items())
        middle, worst = statistics.median(ms.values()), max(ms, key=ms.get)
        body += f'<path d="M{left} {up(middle, base):.1f}H{right}" stroke="{BONE}" stroke-width="1.5" stroke-dasharray="6 4"/>' + text(right + 14, up(middle, base) + 5, f"median {middle:.1f} ms", 15, BONE)
        x, y = left + (worst + .5) * (right - left) / 1000, up(ms[worst], base)
        side = -1 if x > right - 160 else 1
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="none" stroke="{BONE}" stroke-width="1.5"/>' + text(x + side * 12, y + 5, f"longest {ms[worst]:.1f} ms", 15, BONE, "end" if side < 0 else "start")
    for i in (1, 250, 500, 750, 1000):
        body += text(left + i * (right - left) / 1000, base + 24, f"{i:,}", 13, anchor="middle")
    body += text((left + right) / 2, base + 48, "kill number", 14, anchor="middle")
    return chart(1300, base + 70, "5,000 deaths, 5,000 survived", "How long the machine stood still at each, counted from the signal. Log scale. Nested KVM on shared GitHub runners.", body)


def crowd():
    """Each of 200 machines on the real server, in each round: when it went on, from the first kill."""
    real, body, left, right, top = root / "evidence/2027-01-01-real-server", "", 96, 1230, 150
    across = lambda ms: left + ms * (right - left) / 400
    y, count = top, 0
    for name, said in (("many", "The monitor of each of 200 machines killed at once, ten times"), ("many-everything", "Every process of virtax killed at once, with 201 machines on it, five times")):
        rounds = json.loads((real / f"{name}.json").read_text())["rounds"]
        assert all(one["went_on"] == one["machines"] == len(one["gone_on_ms"]) for one in rounds)
        body += text(left, y - 14, said, 17, BONE, weight=500)
        for one in rounds:
            y += 26
            count += one["went_on"]
            body += f'<path d="M{left} {y}H{right}" stroke="{LINE}"/>' + text(left - 12, y + 5, str(one["round"]), 13, anchor="end")
            body += "".join(f'<circle cx="{across(ms):.1f}" cy="{y}" r="3.4" fill="{EMBER}" fill-opacity=".5"/>' for ms in one["gone_on_ms"])
            last = max(one["gone_on_ms"])
            body += text(across(last) + 12, y + 5, f"all {one['went_on']} by {last:.0f} ms", 13, BONE)
        y += 62
    y -= 30
    for tick in range(0, 401, 50):
        body = f'<path d="M{across(tick):.1f} {top + 14}V{top + 272}M{across(tick):.1f} {top + 336}V{y - 14}" stroke="{LINE}"/>' + body + text(across(tick), y + 6, f"{tick} ms", 13, anchor="middle")
    body += text((left + right) / 2, y + 32, "from the first kill of the round until the machine ran again, a dot for each machine", 14, anchor="middle")
    return chart(1300, y + 56, f"{count:,} deaths, {count:,} survived", "One m5zn.metal server with 48 processors and no hypervisor under it.", body)


def stages():
    said = json.loads((root / "evidence/2026-12-28-moved/stages.json").read_text())["kills"]
    middle = sorted(said, key=sum)[450:550]
    parts = [sum(k[i] for k in middle) / 1e5 for i in range(5)]
    names = [("Read the machine", "the keeper wakes and reads the processors from KVM"), ("Free its devices", "disk sessions closed, taps taken from vhost"),
             ("Start a process", "the rest of the time, not measured by itself"), ("prepare", "virtax's own: memory mapped, a new KVM machine"), ("restore", "virtax's own: state set, processors run")]
    body, at, left, wide, most = "", 0, 500, 700, math.ceil(sum(parts))
    for tick in range(0, most + 1, 2):
        x = left + tick * wide / most
        body += f'<path d="M{x:.1f} 108V398" stroke="{LINE}"/>' + text(x, 420, f"{tick} ms", 13, anchor="middle")
    for n, ((name, what), ms) in enumerate(zip(names, parts)):
        y = 122 + n * 56
        x, w = left + at * wide / most, ms * wide / most
        body += text(40, y + 11, name, 17, BONE, weight=500) + text(40, y + 31, what, 14)
        body += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="22" rx="4" fill="{EMBER}"/>'
        body += text(x + w + 10, y + 17, f"{ms:.1f} ms", 15, BONE) if at + ms < most - 2 else text(x - 10, y + 17, f"{ms:.1f} ms", 15, BONE, "end")
        at += ms
    return chart(1240, 446, f"Where {at:.1f} milliseconds go", "Mean of the 100 middle ones of 1,000 kills of the monitor", body)


def cost():
    # The last lines of each run: what was measured, and the mean of either monitor.
    runs = [{key: (float(stock), float(nine)) for key, stock, nine in re.findall(r"^(\w+) +virtax +([\d.]+) +nine lives +([\d.]+)", p.read_text(), re.M)}
            for p in sorted((root / "evidence/cost-v0.4.0").glob("*.txt"))]
    assert len(runs) == 10
    body, left, right = "", 330, 1040
    across = lambda v: left + (v + 30) * (right - left) / 60
    for tick in range(-20, 21, 10):
        body += f'<path d="M{across(tick):.1f} 108V430" stroke="{ASH if tick == 0 else LINE}"/>' + text(across(tick), 454, f"{tick:+d}%" if tick else "same as stock", 13, anchor="middle")
    for n, (key, name, what) in enumerate((("reads", "Disk reads", "per second"), ("writes", "Synced disk writes", "per second"), ("round_trips", "Network round trips", "per second"), ("counting", "Compute", "steps per second"), ("ready_s", "Time until ready", "seconds, less is better"))):
        y = 140 + n * 62
        diffs = [(r[key][1] / r[key][0] - 1) * 100 for r in runs]
        body += text(40, y + 2, name, 17, BONE, weight=500) + text(40, y + 22, what, 14)
        body += "".join(f'<circle cx="{across(d):.1f}" cy="{y}" r="5" fill="{EMBER}" fill-opacity=".6" stroke="#130b09"/>' for d in diffs)
        m = statistics.mean(diffs)
        body += f'<path d="M{across(m):.1f} {y - 16}V{y + 16}" stroke="{BONE}" stroke-width="3"/>' + text(right + 24, y + 5, f"mean {m:+.1f}%".replace("+0.0", "0.0").replace("-0.0", "0.0"), 15, BONE)
    return chart(1220, 480, "What it costs a machine that nobody kills", "Patched monitor against virtax's own: a dot for each of ten runs on virtax 0.1.30, a bar for their mean", body)


# --- Diagrams ------------------------------------------------------------------------------------

def box(x, y, w, name, sub, edge="#5a4038", fill="#211512", h=72):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{edge}" stroke-width="1.5"/>'
            + text(x + w / 2, y + h / 2 - 3, name, 17, BONE, "middle", 600) + text(x + w / 2, y + h / 2 + 18, sub, 12, ASH, "middle", more='class="m"'))


def label(x, y, said, fill=ASH):
    w = len(said) * 7.3 + 12
    return f'<rect x="{x - w / 2:.1f}" y="{y - 13}" width="{w:.1f}" height="18" fill="#130b09"/>' + text(x, y, said, 11.5, fill, "middle", more='class="m" letter-spacing=".04em"')


def arrow(path, fill=ASH, dash=""):
    head = {ASH: "a", AMBER: "b", EMBER: "c"}[fill]
    return f'<path d="{path}" fill="none" stroke="{fill}" stroke-width="1.6" {dash and "stroke-dasharray=" + repr(dash)} marker-end="url(#{head})"/>'


HEADS = "<defs>" + "".join(f'<marker id="{i}" markerWidth="9" markerHeight="8" refX="8" refY="4" orient="auto"><path d="M0 0L9 4L0 8z" fill="{c}"/></marker>' for i, c in (("a", ASH), ("b", AMBER), ("c", EMBER))) + "</defs>"


def zone(x, y, w, h, at, line, name):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#f5ebdd08" stroke="#5a4038" stroke-dasharray="4 4"/>' + text(at, line, name, 13, ASH, more='class="m"')


def architecture():
    body = HEADS + zone(40, 104, 728, 188, 300, 278, "one address space, one table of descriptors") + zone(40, 420, 728, 236, 196, 446, "host kernel")
    body += arrow("M240 220H312") + label(276, 206, "NOTES")
    body += arrow("M496 220H560", AMBER) + label(528, 206, "READS", AMBER)
    body += arrow("M744 220H840", AMBER) + label(804, 206, "STARTS", AMBER)
    body += arrow("M688 184V156Q688 148 680 148H152Q144 148 144 156V178", ASH, "5 4") + label(404, 138, "SLEEPS ON ITS PIDFD")
    body += arrow("M112 256V466") + label(76, 372, "RUNS")
    body += arrow("M176 472V344Q176 336 184 336H644Q652 336 652 328V262", AMBER) + label(404, 326, "REGISTERS, CLOCK, INTERRUPT CONTROLLERS", AMBER)
    body += arrow("M880 256V364Q880 372 872 372H412Q404 372 404 380V466", AMBER) + label(560, 362, "MAPS BY NAME", AMBER)
    body += arrow("M936 256V396Q936 404 928 404H664Q656 404 656 412V466", AMBER) + label(850, 394, "IS HANDED", AMBER)
    body += arrow("M992 256V466", AMBER) + label(1042, 372, "JOINS AGAIN", AMBER)
    body += arrow("M744 604H748Q756 604 756 596V246Q756 238 750 238H746", EMBER) + label(836, 444, "MAKES A KEEPER", EMBER)
    body += box(64, 568, 680, "Nine Lives' kernel module", "holds the memory and the descriptors when monitor and keeper die together", EMBER, "#3a1710")
    body += box(64, 184, 176, "Monitor", "virtax-vmm", EMBER, "#3a1710") + box(312, 184, 184, "Journal", "two pages a part") + box(560, 184, 184, "Keeper", "clone(CLONE_VM)", AMBER, "#38270f")
    body += box(840, 184, 192, "New monitor", "virtax-vmm", EMBER, "#3a1710")
    body += box(64, 472, 176, "KVM", "processors, clock") + box(312, 472, 184, "Guest memory", "virtax's module") + box(560, 472, 184, "tap, vhost-net", "packets") + box(840, 472, 192, "Storage server", "disks")
    body += f'<path d="M40 692H70" stroke="{ASH}" stroke-width="2"/>' + text(80, 697, "while the machine runs", 14) + f'<path d="M270 692H300" stroke="{AMBER}" stroke-width="2"/>' + text(310, 697, "after the monitor's death", 14)
    body += f'<path d="M510 692H540" stroke="{EMBER}" stroke-width="2"/>' + text(550, 697, "after the death of both", 14)
    return chart(1112, 720, "Who holds what", "The monitor dies. What it alone knew is in the journal, and the keeper still has everything else open.", body)


def boundary():
    """What goes on after which loss: what is installed, and what is an experiment."""
    bank = json.loads((root / "evidence/2027-01-01-bank/concurrent.json").read_text())
    assert bank["passed"] and len(bank["concurrent"]) + len(bank["acks"]) == 15
    ours = (("The monitor crashes or is killed", "the keeper", "1,000 of 1,000, twice"),
            ("Monitor and keeper die together", "the kernel module", "1,000 of 1,000"),
            ("Every process of virtax dies, 501 machines on it", "the kernel module", "1,503 of 1,503"),
            ("The storage server dies as well", "the keeper, and the disk follows", "60 of 60"),
            ("A new build of the monitor is broken", "the build before it", f"{bank['events'][2]['pause_us'] / 1000:.1f} ms, PostgreSQL sessions kept"))
    lost = [json.loads(line) for line in (root / "evidence/2027-01-02-lost-server/final.jsonl").read_text().splitlines()]
    def went(*kinds):
        of = [turn for turn in lost if turn["kind"] in kinds]
        assert all(turn["ok"] for turn in of)
        return f"{len(of)} of {len(of)}, at most {max(turn['client_waited_s'] for turn in of):.1f} s"
    stood = (("Its server's Linux is reset, or panics", "the server that stands by", went("reset", "panic")),
             ("Its server is cut from the network", "the server that stands by", went("cut")),
             ("The server that stands by is lost", "its own server", went("standby")))
    tried = (("The database's machine stops", "a synchronous standby", "the server"),
             ("A copy of the service is killed", "a warm copy", "the gateway"),
             ("It is killed again after the repair", "a copy made meanwhile", "the gateway"),
             ("All of virtax on one server is killed", "a second server, after 27 and 28 s", "the gateway and its journal"),
             ("The host of a Linux in QEMU is lost", "a copy that runs already", "the second host"))
    body, y = "", 112
    def part(title, heads, rows, edge, fill, dash):
        nonlocal body, y
        tall = 74 + 38 * len(rows)
        body += f'<rect x="40" y="{y}" width="1120" height="{tall}" rx="12" fill="{fill}" stroke="{edge}" stroke-width="1.5" {dash}/>' + text(64, y + 34, title, 18, BONE, weight=600)
        for x, head in zip((64, 520, 840), heads):
            body += text(x, y + 60, head, 13, more='class="m"')
        for n, row in enumerate(rows):
            at = y + 92 + 38 * n
            body += f'<path d="M64 {at - 24}H1136" stroke="{LINE}"/>'
            for x, said in zip((64, 520, 840), row):
                body += text(x, at, said, 16, BONE if x == 64 else "#e6d9ca")
        y += tall + 20
    part("Nine Lives, as it is installed: the same machine goes on", ("what is lost", "kept by", "measured"), ours, EMBER, "#2a120d", "")
    part("With a second server that stands by: the same machine goes on", ("what is lost", "kept by", "measured: survived, the client waited"), stood, AMBER, "#21160d", "")
    part("Experiments: another copy answers in its place", ("what is lost", "answered by", "has to stay up"), tried, "#8a766b", "#1a1210", 'stroke-dasharray="6 5"')
    return chart(1200, y + 20, "What is lost, and what goes on", "Above, one server whose Linux still runs is enough. In the middle, a second server has each round before the world sees it. Below, a second copy answers.", body)


def lost():
    """One server is lost under a machine that another one stands by for. The times are the protocol's and AWS's."""
    turns = [json.loads(line) for line in (root / "evidence/2027-01-02-lost-server/final.jsonl").read_text().splitlines()]
    longest = max(turn["client_waited_s"] for turn in turns)
    assert len(turns) == 17 and all(turn["ok"] for turn in turns)
    xs = dict(client=170, a=450, b=730, log=1010)
    names = dict(client=("Client", "one TCP connection", "#5a4038"), a=("Server A", "runs the machine", EMBER), b=("Server B", "stands by", AMBER), log=("Cluster log", "virtax's own", "#5a4038"))
    body = HEADS
    for key, x in xs.items():
        body += f'<path d="M{x} 170V{512 if key == "a" else 838}" stroke="#5a4038" stroke-width="1.4" stroke-dasharray="4 4"/>'
    def says(y, frm, to, words, fill=ASH, dash=""):
        a, b = xs[frm], xs[to]
        return arrow(f"M{a} {y}H{b - 2 if b > a else b + 2}", fill, dash) + label((a + b) / 2, y - 12, words, fill)
    def part(y, tall, name):
        return f'<rect x="40" y="{y}" width="1100" height="{tall}" rx="12" fill="#f5ebdd06" stroke="#5a4038" stroke-dasharray="4 4"/>' + text(56, y + 24, name, 14, BONE, weight=600)
    body += part(196, 268, "Many times a second") + part(548, 296, "Once")
    body += says(250, "client", "a", "1  A QUESTION") + says(298, "a", "b", "2  STATE, PAGES, DISK MARKS", AMBER)
    body += text(xs["a"] - 14, 342, "3  the answer waits here", 14, BONE, "end") + f'<circle cx="{xs["a"]}" cy="337" r="6" fill="{AMBER}"/>'
    body += says(386, "b", "a", "4  I HAVE IT", AMBER) + says(432, "a", "client", "5  ONLY NOW THE ANSWER")
    body += f'<path d="M438 500L462 524M462 500L438 524" stroke="{EMBER}" stroke-width="3.5"/>' + text(478, 518, "Server A is lost: reset, panicked or cut off", 15, EMBER, weight=600)
    body += text(xs["b"] + 14, 594, "6  nothing heard for 3 s", 14, BONE) + f'<circle cx="{xs["b"]}" cy="589" r="6" fill="{AMBER}"/>'
    body += says(642, "b", "log", "7  MAY I HAVE IT?", EMBER) + says(690, "log", "b", "8  IT IS YOURS, NOT A'S", EMBER)
    body += text(xs["b"] + 14, 734, "9  prepare, restore: the machine runs", 14, BONE) + f'<circle cx="{xs["b"]}" cy="729" r="6" fill="{EMBER}"/>'
    body += says(778, "client", "b", "10  TCP SENDS AGAIN") + says(822, "b", "client", f"11  THE NEXT ANSWER, AFTER {longest:.1f} S AT MOST", AMBER)
    for key, x in xs.items():
        body += box(x - 90, 108, 180, *names[key], h=62)
    return chart(1180, 870, "A server is lost, and the connection goes on", f"Each answer waits until the other server has all that led to it. {len(turns)} of {len(turns)} on AWS.", body)


def takeover():
    said = json.loads((root / "evidence/2026-12-28-moved/stages.json").read_text())["kills"]
    middle = sorted(said, key=sum)[450:550]
    ends = [sum(sum(k[:i]) for k in middle) / 1e5 for i in range(6)]
    xs = dict(monitor=250, journal=430, keeper=610, kvm=790, heir=970)
    names = dict(monitor=("Monitor", EMBER), journal=("Journal", "#5a4038"), keeper=("Keeper", AMBER), kvm=("KVM", "#5a4038"), heir=("New monitor", EMBER))
    body = HEADS
    for key, x in xs.items():
        body += f'<path d="M{x} {470 if key == "heir" else 160}V{232 if key == "monitor" else 762}" stroke="#5a4038" stroke-width="1.4" stroke-dasharray="4 4"/>'
    y = 200
    def says(frm, to, words, fill=ASH, dash=""):
        a, b = xs[frm], xs[to]
        return arrow(f"M{a} {y}H{b - 2 if b > a else b + 2}", fill, dash) + label((a + b) / 2 if abs(a - b) < 200 else (a + b) / 2, y - 12, words, fill)
    def when(ms, words):
        return f'<path d="M150 {y}H1090" stroke="{LINE}"/>' + text(40, y + 5, f"{ms:.1f} ms", 15, BONE, weight=500) + text(1100, y + 5, words, 14, anchor="start")
    body += says("monitor", "journal", "EACH DEVICE WRITE")
    y = 246
    body += when(0, "") + f'<path d="M240 236L260 256M260 236L240 256" stroke="{EMBER}" stroke-width="3.5"/>' + text(274, 238, "SIGKILL", 14, EMBER, weight=600)
    y = 296; body += says("kvm", "keeper", "REGISTERS, CLOCK", AMBER)
    y = 336; body += says("journal", "keeper", "DEVICE STATE", AMBER)
    y = 376; body += when(ends[1], "state joined")
    y = 412; body += when(ends[2], "devices freed")
    y = 452; body += says("keeper", "heir", "STARTS, HANDS OVER DESCRIPTORS AND STATE", AMBER)
    y = 496; body += when(ends[3], "process runs")
    y = 536; body += says("heir", "kvm", "NEW MACHINE")
    y = 576; body += when(ends[4], "prepared")
    y = 616; body += says("heir", "keeper", "COMPARE-AND-SWAP: IT IS MINE", EMBER)
    y = 656; body += says("heir", "kvm", "RUN")
    y = 700; body += when(ends[5], "machine runs")
    y = 740; body += text(610, 745, "ends", 14, anchor="middle", more='stroke="#130b09" stroke-width="6" paint-order="stroke"') + text(970, 745, "has a keeper of its own", 14, anchor="middle", more='stroke="#130b09" stroke-width="6" paint-order="stroke"')
    for key, x in xs.items():
        body += box(x - 74, 112, 148, names[key][0], {"monitor": "dies", "journal": "shared memory", "keeper": "wakes", "kvm": "kernel", "heir": "takes over"}[key], names[key][1], h=58)
    return chart(1230, 790, "One takeover, step by step", "Times are the mean of the 100 middle ones of 1,000 kills. Not drawn to scale.", body)


# --- Banners -------------------------------------------------------------------------------------

def banner(wide, tall):
    lockup = (root / "brand/lockup.svg").read_text().replace("<svg ", '<svg width="330" ', 1)
    middle = json.loads((run / "nine-monitor.json").read_text())["summary"]["standstill_ms"]["p50"]
    lived = [json.loads(path.read_text())["summary"] for path in run.glob("*-*.json") if path.stem.startswith(("nine-", "held-")) and path.stem != "nine-both"]
    count = sum(one["survived"] for one in lived)
    assert count == sum(one["kills"] for one in lived)
    real = re.search(r"\*\*([\d,]+) deaths, and every machine went on from each", (root / "docs/real-server.md").read_text())[1]
    crowded = json.loads((root / "evidence/2027-01-01-real-server/many-500-everything.json").read_text())["rounds"]
    assert all(one["went_on"] == one["machines"] == 501 for one in crowded)
    facts = ((f"{count:,} / {count:,}", "deaths survived in CI"), (f"{real} / {real}", "on a real server"), ("501 / 501", "killed at once, all back"), (f"{middle:.1f} ms", "median standstill"))
    return f"""<div style="position:relative;width:{wide}px;height:{tall}px;overflow:hidden;background:#0a0302">
    <img src="file://{root}/brand/art/cat.webp" style="position:absolute;right:{-60 if wide < 1400 else 0}px;top:0;height:{tall}px">
    <div style="position:absolute;inset:0;background:linear-gradient(90deg,#0a0302 30%,#0a030200 62%)"></div>
    <div style="position:absolute;left:72px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;width:760px">
      {lockup}
      <h1 style="font-weight:600;font-size:92px;line-height:.98;letter-spacing:-.035em;margin-top:38px">Kill it.<br>It goes on.</h1>
      <p style="font-size:25px;line-height:1.35;color:#d9cbbd;margin-top:24px;white-space:nowrap">Crash, kill or upgrade its monitor. The virtax machine keeps running.</p>
      <div style="display:flex;gap:44px;margin-top:34px">{"".join(f'<div><div style="font-size:29px;font-weight:600">{a}</div><div style="font-size:16px;color:#bfad9f;margin-top:2px">{b}</div></div>' for a, b in facts)}</div>
    </div></div>"""


def shot(page, body, path):
    page.set_content(f"<style>{CSS}</style><body>{body}</body>")
    page.evaluate("document.fonts.ready.then(() => Promise.all([...document.images].map(i => i.decode())))")
    page.locator("body > *").last.screenshot(path=path)


CASTS = {
    "stock": ("virtax's own monitor, killed once", "recorded in real time"),
    "all": ("Every process of virtax on the server, killed at once", "recorded in real time"),
    "kill": ("Nine Lives, the same kill, twice", "recorded in real time"),
    "exec": ("The same command through vx, and through tools/exec", "recorded in real time"),
    "renew": ("A new build of the monitor under five running machines", "recorded in real time"),
    "watch": ("ninelives watch", "recorded in real time"),
}
STILLS = {
    "proof-kills": ("kills-monitor", r"python3|^\{|^\d+ questions|^life|^ ok", "prove/kills: 1,000 kills of the monitor"),
    "proof-shapes": ("shapes", r"python3|^ ok", "prove/shapes: 15 of 15"),
    "proof-points": ("points", r"^\$|^\d+ deaths|deaths at|^ ok", "prove/points: death at each of 26 places"),
    "proof-renew": ("renew", r"^\$|^mch|^It is|^The rest|^MACHINE|^ ok", "prove/renew: a new build, then a broken one"),
    "proof-try": ("try", None, "./try on an empty server"),
    "proof-tests": ("unit-tests", r"^running|test lives|masked_as_its_vmm|dead_vmm_is_waited|carried_out_is_known|^test result", "tools/build test"),
}
DRAWN = {"chart-kills": kills, "chart-stages": stages, "chart-real": crowd, "chart-cost": cost, "architecture": architecture, "boundary": boundary, "takeover": takeover, "lost": lost,
         "banner": lambda: banner(1600, 640), "social": lambda: banner(1280, 640)}


def main(asked):
    with sync_playwright() as play:
        chrome = play.chromium.launch(channel="chrome")
        page = chrome.new_page(viewport=dict(width=1700, height=1200), device_scale_factor=1.5)
        # A page that was set from a string may not read files, so it starts from one.
        with tempfile.NamedTemporaryFile(suffix=".html") as blank:
            page.goto(f"file://{blank.name}")
            for name in asked or [*CASTS, "status", *STILLS, *DRAWN]:
                if name in CASTS:
                    gif(page, name, *CASTS[name])
                elif name == "status":
                    shot(page, term(screens("status")[-1][0], "ninelives status"), out / "status.png")
                elif name in STILLS:
                    source, pick, title = STILLS[name]
                    lines = console(source, pick or r"^mch|^  boot|^Now|^LIFE|^\d +\d|^It is in life|^PASS")
                    shot(page, term(paint(lines), title, "console output of the CI run"), out / f"{name}.png")
                else:
                    shot(page, DRAWN[name](), out / f"{name}.png")
                print(name, flush=True)
        chrome.close()


if __name__ == "__main__":
    main(sys.argv[1:])
