// Builds nine-lives-deck.pptx. Run it after build.py has drawn fig/dark/*.
//
//   npm install pptxgenjs
//   PPTX_SKILL=<folder of Anthropic's pptx skill> node docs/paper/deck.js
//
// The skill's apply_theme.js writes the deck's colours into its theme, which pptxgenjs cannot do.
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const FIG = __dirname + "/fig/dark/";
const OUT = __dirname + "/nine-lives-deck.pptx";
const THEME = {
  name: "Nine Lives", headFontFace: "Arial", bodyFontFace: "Calibri",
  colors: { dk1: "130B09", lt1: "F5EBDD", dk2: "211512", lt2: "BFAD9F", accent1: "FF5A36", accent2: "FFB454", accent3: "4F9BEA",
            accent4: "9C86F2", accent5: "8A766B", accent6: "4A150C", hlink: "FFB454", folHlink: "BFAD9F" },
};
const T = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 by 7.5 inches
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Nine Lives: a virtual machine that outlives its monitor";
pres.author = "LSUDOKO";
const C = pres.SchemeColor;
const INK = C.text1, CHAR = C.text2, BONE = C.background1, ASH = C.background2, EMBER = C.accent1, AMBER = C.accent2, SMOKE = C.accent5, OXBLOOD = C.accent6;
const MONO = "Courier New";

pres.defineSlideMaster({
  title: "Cover", background: { path: FIG + "cover.jpg" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 2.2, w: 7.6, h: 1.3, fontSize: 66, bold: true, color: BONE, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 4.75, w: 6.6, h: 1.3, fontSize: 18, color: ASH, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Content", background: { color: INK },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: 12.13, h: 0.9, fontSize: 32, bold: true, color: BONE, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "NINE LIVES", options: { x: 0.6, y: 6.98, w: 3, h: 0.3, fontSize: 10, color: SMOKE, charSpacing: 3, margin: 0, isTextBox: true } } },
  ],
  slideNumber: { x: 12.13, y: 6.98, w: 0.6, h: 0.3, fontSize: 10, color: SMOKE, align: "right" },
});

let section = "";
const begin = (title) => { section = title; pres.addSection({ title }); };
const slide = (title, notes, layout = "Content") => {
  const s = pres.addSlide({ masterName: layout, sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addNotes(notes);
  return s;
};
const txt = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, color: BONE, fontSize: 14, valign: "top", align: "left" }, o));
const card = (s, x, y, w, h, name, fill = CHAR) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: fill }, objectName: name });
const pic = (s, name, x, y, w, ratio, alt) => s.addImage({ path: FIG + name + ".png", x, y, w, h: w * ratio, altText: alt });
const kicker = (s, text, x, y, w, color = AMBER) => txt(s, text, { x, y, w, h: 0.3, fontSize: 11, bold: true, color, charSpacing: 3 });
const chartText = { catAxisLabelColor: T.lt2, valAxisLabelColor: T.lt2, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 12,
  valAxisLabelFontSize: 11, valGridLine: { color: "3A2620", size: 0.75 }, catGridLine: { style: "none" }, showValue: true, dataLabelColor: T.lt1,
  dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "0.0", dataLabelPosition: "outEnd", showTitle: true, titleColor: T.lt1,
  titleFontSize: 14, titleFontFace: "+mn-lt", valAxisLineShow: false };

// --- Opening -------------------------------------------------------------------------------------
begin("Opening");
{
  const s = slide("Nine Lives", "Nine Lives is a patch to virtax after which a running machine survives the death of its own monitor. Made for the virtax holiday hackathon.", "Cover");
  kicker(s, "VIRTAX HOLIDAY HACKATHON   ·   v0.3.0   ·   DECEMBER 2026", 0.6, 1.75, 7.6);
  txt(s, "Kill it. It goes on.", { x: 0.6, y: 3.55, w: 7.6, h: 0.7, fontSize: 32, color: EMBER, bold: true });
  s.addText("A running virtax machine that survives kill -9 of its own monitor. Same memory, same boot, same TCP connections, every disk block as it was written.", { placeholder: "body" });
}
{
  const s = slide("When the monitor dies, the machine dies", "virtax runs each machine in one process, its monitor. On stock virtax the machine is gone with it. The right column is what changes.");
  card(s, 8.3, 1.55, 4.43, 5.2, "With Nine Lives", OXBLOOD);
  kicker(s, "WHAT HAPPENS", 0.6, 1.75, 3.5, SMOKE); kicker(s, "VIRTAX 0.1.25", 4.4, 1.75, 3.7, ASH); kicker(s, "WITH NINE LIVES", 8.55, 1.75, 3.9);
  const rows = [
    ["The monitor crashes or is killed", "The machine is gone", "Stands still for some tens of milliseconds and goes on"],
    ["Memory and running processes", "Lost", "Kept"],
    ["Open TCP connections", "Lost", "Kept"],
    ["The storage server dies in the same instant", "The machine is gone", "Goes on, and its disk when the server is back"],
    ["A new build of the monitor", "Drain or restart every machine", "ninelives renew, in place, with no draining"],
  ];
  rows.forEach(([what, stock, nine], n) => {
    const y = 2.3 + n * 0.88;
    txt(s, what, { x: 0.6, y, w: 3.6, h: 0.75, fontSize: 14, color: ASH });
    txt(s, stock, { x: 4.4, y, w: 3.7, h: 0.75, fontSize: 15 });
    txt(s, nine, { x: 8.55, y, w: 3.95, h: 0.75, fontSize: 15, bold: true });
  });
}
{
  const s = slide("4,000 deaths, and nothing lost", "One run on GitHub's shared runners with nested KVM, 28 December 2026. Four machines, a thousand deaths each. The times are those of that server.");
  const stats = [
    ["4,000", "of 4,000 induced deaths survived", "killed, killed at random among four victims, killed young, crashed"],
    ["14.4 ms", "median standstill when the monitor is killed", "the longest of any kind was 361.7 ms"],
    ["0", "answers or disk blocks lost, repeated or wrong", "746,036 answers and 813,234 blocks were checked"],
    ["237", "deaths forced at 26 named places", "by SIGKILL, a bad address, abort and a panic"],
  ];
  stats.forEach(([big, what, more], n) => {
    const x = 0.6 + n * 3.09;
    card(s, x, 1.75, 2.85, 3.75, "Stat " + (n + 1));
    txt(s, big, { x: x + 0.25, y: 2.0, w: 2.5, h: 0.9, fontSize: 38, bold: true, color: EMBER, valign: "middle" });
    txt(s, what, { x: x + 0.25, y: 3.05, w: 2.4, h: 1.0, fontSize: 16, bold: true });
    txt(s, more, { x: x + 0.25, y: 4.2, w: 2.4, h: 1.1, fontSize: 12, color: ASH });
  });
  txt(s, "One run of 28 December 2026 on GitHub's runners: KVM is nested and the server is shared, so read the times as those of that server.", { x: 0.6, y: 5.85, w: 12.13, h: 0.7, fontSize: 14, color: ASH });
}

// --- Design --------------------------------------------------------------------------------------
begin("Design");
{
  const s = slide("Almost all of the machine is still there", "Memory has a name in virtax's kernel module. Registers stay in KVM while somebody holds the descriptors. Disks are served by another process. Two things are missing: somebody who has the descriptors, and what the devices were told.");
  pic(s, "architecture", 0.87, 1.55, 11.6, 372 / 840, "Diagram: monitor, journal and keeper share one address space and the descriptors of KVM, guest memory and the taps. After a death the keeper hands the machine to a new monitor, which maps the memory by name and joins the storage server again.");
}
{
  const s = slide("A keeper, and a journal", "KVM answers only the address space that made a machine, so passing descriptors to another process does not help. The keeper shares the monitor's memory and still outlives it.");
  const points = [
    ["Made by clone(CLONE_VM | CLONE_FILES)", "KVM answers the address space that made a machine. The keeper lives in the monitor's memory, and a SIGKILL of the monitor does not reach it."],
    ["It takes no lock", "A dead thread may hold any lock for ever. The keeper calls the kernel without the C library and has an allocator of its own."],
    ["Two pages a part, one store", "What devices were told is written before the machine goes on. A death at any instruction leaves each part as it was or as it is."],
  ];
  points.forEach(([head, body], n) => {
    const y = 1.75 + n * 1.65;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y: y + 0.02, w: 0.42, h: 0.42, fill: { color: EMBER }, objectName: "Number " + (n + 1) });
    txt(s, String(n + 1), { x: 0.6, y: y + 0.02, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: INK, align: "center", valign: "middle" });
    txt(s, head, { x: 1.25, y, w: 5.6, h: 0.45, fontSize: 18, bold: true, valign: "middle" });
    txt(s, body, { x: 1.25, y: y + 0.5, w: 5.6, h: 1.05, fontSize: 14, color: ASH });
  });
  pic(s, "journal", 7.35, 1.75, 5.38, 292 / 400, "Diagram: a part of the journal has a selector and two pages. The new state goes to the spare page, and one store of a number puts it in use.");
}
{
  const s = slide("The write in the middle", "The one hard question: a processor stopped at a device access when the monitor died. Each page of the journal names the exit it was written for, and that settles it.");
  txt(s, "A processor was stopped at an access to a device. Did the device have it?", { x: 0.6, y: 1.65, w: 6.5, h: 0.9, fontSize: 20, bold: true });
  const rows = [
    ["The journal has that exit", "The device has the write. Nothing is made twice."],
    ["It does not", "The new monitor makes the write, once. Nothing is lost."],
    ["It was a read", "Dropped. KVM has not moved past it, so the machine reads again."],
    ["The monitor crashed at that very write", "It is left out. The machine loses one write and lives."],
  ];
  rows.forEach(([head, body], n) => {
    const y = 2.8 + n * 0.98;
    card(s, 0.6, y, 6.5, 0.84, "Case " + (n + 1));
    txt(s, head, { x: 0.82, y: y + 0.1, w: 6.1, h: 0.32, fontSize: 15, bold: true, color: AMBER, valign: "middle" });
    txt(s, body, { x: 0.82, y: y + 0.43, w: 6.1, h: 0.32, fontSize: 14, valign: "middle" });
  });
  pic(s, "middle", 7.75, 1.55, 4.98, 412 / 400, "Flow chart: a read is dropped; a write the journal has is left alone; a write it does not have is made once, unless the monitor crashed at it, in which case it is left out.");
}
{
  const s = slide("A takeover takes 14 milliseconds", "Mean of the 100 middle ones of a thousand kills of the monitor, read from the monitors' own log. The new monitor builds the machine with virtax's own prepare and restore, the code that moves machines between servers.");
  pic(s, "stages", 0.6, 1.75, 12.13, 292 / 840, "Timeline: the keeper reads the machine for 4.3 ms and stops what served it for 0.6 ms; the new process starts in 3.1 ms, prepares for 2.4 ms and restores for 4.0 ms. The machine stands still for 14.4 ms.");
  txt(s, "Mean of the 100 middle ones of 1,000 kills, from the monitors' own log. The new monitor builds the machine with virtax's own prepare and restore, and no stage waits for the disk.", { x: 0.6, y: 6.05, w: 12.13, h: 0.7, fontSize: 14, color: ASH });
}
{
  const s = slide("One owner, and another try", "One compare-and-swap in shared memory says whose the machine is. Before it the keeper has the machine and tries another monitor if this one fails. After it the new monitor has a keeper of its own.");
  pic(s, "lifecycle", 0.6, 1.75, 12.13, 290 / 840, "State diagram: running, held by the keeper, a new monitor builds it, and back to running by one compare-and-swap. A monitor that fails is followed by another. Nine short lives or an order to stop end the machine.");
  txt(s, "The keeper tries for up to 40 seconds: the build that ran, and every third time the build that is installed. The new monitor may be killed too, at its work or just after it.", { x: 0.6, y: 6.05, w: 12.13, h: 0.7, fontSize: 14, color: ASH });
}

// --- Proof ---------------------------------------------------------------------------------------
begin("Proof");
{
  const s = slide("Every kind of death, survived", "A thousand deaths to each of four machines. In the second kind one of four victims is drawn each time: the monitor, the keeper, the new monitor at its work, or just after.");
  const kinds = ["Monitor killed", "One of four at random", "New monitor killed young", "Monitor crashed"];
  s.addChart(pres.charts.BAR, [
    { name: "Median", labels: kinds, values: [14.4, 18.6, 17.1, 17.3] },
    { name: "99 of 100 within", labels: kinds, values: [156.8, 60.4, 40.2, 79.6] },
    { name: "Longest", labels: kinds, values: [226.7, 82.0, 49.2, 361.7] },
  ], Object.assign({}, chartText, { x: 0.6, y: 1.55, w: 8.3, h: 5.25, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: [T.accent1, T.accent2, T.accent5], showLegend: true, legendPos: "b", legendColor: T.lt1, legendFontFace: "+mn-lt", legendFontSize: 12,
    title: "How long the machine stood still, in milliseconds", valAxisMaxVal: 400, valAxisMajorUnit: 100 }));
  const notes = [["1,000 of 1,000", "survived, in each of the four kinds"], ["30 of 4,000", "took over 100 ms, mostly before the new process was up"], ["0 of 1", "on virtax's own monitor: the first kill ends the machine"]];
  notes.forEach(([big, what], n) => {
    const y = 1.75 + n * 1.65;
    card(s, 9.2, y, 3.53, 1.45, "Note " + (n + 1));
    txt(s, big, { x: 9.42, y: y + 0.15, w: 3.1, h: 0.55, fontSize: 26, bold: true, color: n === 2 ? ASH : EMBER, valign: "middle" });
    txt(s, what, { x: 9.42, y: y + 0.75, w: 3.1, h: 0.6, fontSize: 14, color: BONE });
  });
}
{
  const s = slide("A crash is worse than a kill", "SIGKILL is the mildest way to die. A monitor that breaks by itself brings three troubles of its own.");
  const cards = [
    ["The core dump", "The kernel tells nobody of the death until the dump is written. The machine would stand still that long.", "No dump. The signal, the instruction and the address go to the monitor's log."],
    ["A panic", "It ends one thread. The monitor lives on with a processor that does not run, and nobody notices.", "A panic of a thread that serves the machine ends the monitor, and the keeper takes over."],
    ["The same write again", "The write that broke the monitor is made by the next one, and breaks it as well.", "The keeper sees at which write a monitor crashed and leaves it out for the next."],
  ];
  cards.forEach(([head, alone, now], n) => {
    const x = 0.6 + n * 4.125;
    card(s, x, 1.7, 3.88, 4.6, head);
    txt(s, head, { x: x + 0.28, y: 1.95, w: 3.32, h: 0.5, fontSize: 22, bold: true, valign: "middle" });
    kicker(s, "ON ITS OWN", x + 0.28, 2.7, 3.32, ASH);
    txt(s, alone, { x: x + 0.28, y: 3.05, w: 3.32, h: 1.35, fontSize: 14, color: ASH });
    kicker(s, "NOW", x + 0.28, 4.55, 3.32, EMBER);
    txt(s, now, { x: x + 0.28, y: 4.9, w: 3.32, h: 1.5, fontSize: 14 });
  });
}
{
  const s = slide("Death at 26 chosen places", "A kill from outside might never hit the few instructions between two stores. So a build for the proof alone can be told to die at each of 26 named places.");
  txt(s, "237", { x: 0.6, y: 1.6, w: 3.2, h: 1.1, fontSize: 66, bold: true, color: EMBER, valign: "middle" });
  txt(s, "deaths at 26 named places, all survived. No write made twice, none lost.", { x: 0.6, y: 2.75, w: 6.3, h: 0.75, fontSize: 18, bold: true });
  txt(s, [
    { text: "A kill from outside may never hit the instructions that lie between two stores.", options: { bullet: true, breakLine: true } },
    { text: "A build for the proof alone dies where it is told: by SIGKILL, a bad address, abort or a panic.", options: { bullet: true, breakLine: true } },
    { text: "Four processors write to a device that counts, so a write made twice or lost is seen at once.", options: { bullet: true, breakLine: true } },
    { text: "It found a fault that 4,000 random kills had not.", options: { bullet: true } },
  ], { x: 0.6, y: 3.75, w: 6.3, h: 2.9, fontSize: 15, color: ASH, paraSpaceAfter: 8 });
  pic(s, "places", 7.6, 1.5, 5.13, 416 / 400, "Bar chart: the number of deaths at each of 26 places, by SIGKILL, a bad address, abort and a panic. Most places have 8 deaths, the most is 28.");
}
{
  const s = slide("A new build, with no draining", "An update takes the way of a death, so each kill proves it as well. If the new build cannot take a machine on, the machine goes on under the build it had.");
  const names = ["1", "2", "3", "4", "5", "6"];
  s.addChart(pres.charts.BAR, [{ name: "Standstill", labels: names, values: [36.0, 54.5, 82.0, 89.9, 180.3, 364.9] }],
    Object.assign({}, chartText, { x: 0.6, y: 1.55, w: 6.2, h: 5.2, barDir: "col", barGapWidthPct: 70, chartColors: [T.accent1], showLegend: false,
      title: "Six machines put under a new build: standstill in milliseconds", valAxisMaxVal: 400, valAxisMajorUnit: 100, showCatAxisTitle: true,
      catAxisTitle: "machine", catAxisTitleColor: T.lt2, catAxisTitleFontSize: 11, catAxisTitleFontFace: "+mn-lt" }));
  const points = [
    ["ninelives renew", "Machines at work go on under the build that is installed, one after the other. None is started again."],
    ["A broken build", "The first machine went on under the build before it, and the others were left alone."],
    ["Across releases", "From v0.2.0 on virtax 0.1.23 to this build, back, and on again: 20.3 to 115.5 ms."],
    ["A command that goes on", "tools/exec carried 8,191,654 bytes through 50 deaths, every line once and in order."],
  ];
  points.forEach(([head, body], n) => {
    const y = 1.6 + n * 1.3;
    txt(s, head, { x: 7.2, y, w: 5.53, h: 0.4, fontSize: 17, bold: true, color: AMBER, valign: "middle" });
    txt(s, body, { x: 7.2, y: y + 0.42, w: 5.53, h: 0.8, fontSize: 14 });
  });
}
{
  const s = slide("What it costs a machine that nobody kills", "The patched monitor against virtax's own, over all nine CI runs that finished with the patches of v0.2.0. One run had synced writes 23% slower, another had them 18% faster. The 95% interval of each mean includes zero.");
  pic(s, "cost", 0.6, 1.7, 7.0, 232 / 400, "Dot chart: the patched monitor against stock over nine runs in five measures. The means are plus 1.2, plus 1.2, minus 2.0, minus 0.9 and plus 3.3 percent.");
  const stats = [["+0.2 MiB", "of memory for the monitor, in every run"], ["No steady cost", "in speed: the means of nine runs are within 3.3% of stock"]];
  stats.forEach(([big, what], n) => {
    const y = 1.7 + n * 1.75;
    card(s, 8.0, y, 4.73, 1.55, "Cost " + (n + 1));
    txt(s, big, { x: 8.25, y: y + 0.15, w: 4.25, h: 0.6, fontSize: 30, bold: true, color: EMBER, valign: "middle" });
    txt(s, what, { x: 8.25, y: y + 0.82, w: 4.25, h: 0.6, fontSize: 14 });
  });
  txt(s, "Single runs on a shared server differ from \u221223% to +19%, so a cost of some percent could hide there.", { x: 8.0, y: 5.3, w: 4.73, h: 1.0, fontSize: 14, color: ASH });
}

// --- Outcome -------------------------------------------------------------------------------------
begin("Outcome");
const cell = (text, o = {}) => ({ text, options: Object.assign({ fontSize: 14, color: BONE, fill: { color: CHAR }, valign: "middle", margin: [0.08, 0.14, 0.08, 0.14] }, o) });
const head = (text) => cell(text, { fontSize: 11, bold: true, color: ASH, fill: { color: INK }, charSpacing: 2 });
const border = { type: "solid", pt: 1, color: T.dk1 };
{
  const s = slide("Four faults found in virtax, all four fixed", "Killing a system thousands of times exercises paths that its ordinary tests do not. All four were reported with the lines of code and the runs, and virtax fixed them in 0.1.24.");
  const rows = [
    ["An interrupt raised while its vector is masked is lost", "A guest moves interrupts. It needs no death", "#2419  fixed in 0.1.24", EMBER],
    ["An NMI that KVM reports as an exception cannot be set again", "Intel under Hyper-V, at an NMI that was cut short", "#2422  fixed in 0.1.24", EMBER],
    ["A dead monitor's storage session can delete the next one's socket", "A machine starts again within milliseconds", "#2421  fixed in 0.1.24", EMBER],
    ["A killed storage server leaves a volume that is never served again", "The server dies between two calls", "#2448  fixed in 0.1.24", EMBER],
  ];
  s.addTable([[head("FAULT"), head("SHOWS WHEN"), head("UPSTREAM")]].concat(rows.map(([a, b, c, colour]) => [cell(a, { bold: true }), cell(b, { color: ASH }), cell(c, { color: colour, bold: true })])),
    { x: 0.6, y: 1.6, w: 12.13, colW: [5.2, 3.8, 3.13], rowH: [0.4, 0.95, 0.95, 0.95, 0.95], border, objectName: "Faults" });
  txt(s, "21 more came from reading virtax's code of 0.1.25; six of them are confirmed. Each is reported with a test that fails on virtax as it is, and a mend in upstream/ with which it passes.", { x: 0.6, y: 6.05, w: 12.13, h: 0.7, fontSize: 14, color: ASH });
}
{
  const s = slide("What still ends a machine", "The limits, said plainly. Only x86-64 and virtax 0.1.25 are supported, and all times are from nested KVM on shared runners.");
  const limits = ["Monitor and keeper killed in the same instant", "The kernel's out-of-memory killer, which kills all that share a memory", "The host's kernel",
    "Nine monitors in a row that live under 250 ms each", "A death while the machine is being made or restarts itself"];
  limits.forEach((what, n) => {
    const y = 1.75 + n * 0.95;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y, w: 0.5, h: 0.5, fill: { color: CHAR }, line: { color: EMBER, width: 1.5 }, objectName: "Limit " + (n + 1) });
    txt(s, String(n + 1), { x: 0.6, y, w: 0.5, h: 0.5, fontSize: 15, bold: true, color: EMBER, align: "center", valign: "middle" });
    txt(s, what, { x: 1.35, y, w: 6.0, h: 0.5, fontSize: 16, valign: "middle" });
  });
  card(s, 7.9, 1.75, 4.83, 4.3, "Also");
  kicker(s, "ALSO TRUE", 8.18, 2.0, 4.3);
  txt(s, [
    { text: "Connections over vsock end at a death, vx machine exec among them.", options: { bullet: true, breakLine: true } },
    { text: "An order that was under way may have to be given again.", options: { bullet: true, breakLine: true } },
    { text: "Only x86-64, and only virtax 0.1.25.", options: { bullet: true, breakLine: true } },
    { text: "All times are from nested KVM on shared runners.", options: { bullet: true } },
  ], { x: 8.18, y: 2.45, w: 4.3, h: 3.4, fontSize: 14, paraSpaceAfter: 8 });
}
{
  const s = slide("Where it stands among prior work", "Others recover a failed hypervisor or kernel, or replace a monitor that is alive and takes part. A search of some hours found none that brings a userspace monitor back in place after it died without warning. That is no proof that there is none.");
  const rows = [
    ["ReHype, and Zhou and Tamir (Xen)", "hypervisor", "yes"],
    ["Otherworld", "OS kernel", "yes"],
    ["Remus", "host, with a second host", "yes"],
    ["Orthus", "KVM module and monitor", "no"],
    ["QEMU CPR, Cloud Hypervisor", "userspace monitor", "no"],
    ["Host updates, HyperFresh, HyperTP, Linux LUO", "kernel or hypervisor", "no"],
  ];
  const body = rows.map((r) => r.map((v, n) => cell(v, n ? { color: ASH, align: n > 1 ? "center" : "left" } : {})));
  body.push(["Nine Lives", "userspace monitor", "yes"].map((v, n) => cell(v, { bold: true, fill: { color: OXBLOOD }, align: n > 1 ? "center" : "left" })));
  s.addTable([[head("SYSTEM"), head("WHAT FAILS OR IS REPLACED"), head("WITHOUT WARNING")]].concat(body),
    { x: 0.6, y: 1.6, w: 12.13, colW: [5.6, 4.23, 2.3], rowH: [0.4, 0.56, 0.56, 0.56, 0.56, 0.56, 0.56, 0.56], border, objectName: "Prior work" });
  txt(s, "No published work was found that brings a userspace monitor back in place after it died without warning. That is a search of some hours, and no proof that there is none.", { x: 0.6, y: 6.05, w: 12.13, h: 0.7, fontSize: 14, color: ASH });
}
{
  const s = slide("Try it", "On an empty Ubuntu 26.04 server with an x86-64 processor and /dev/kvm. try installs virtax as a cluster of one, starts a machine that counts, and kills its monitor three times.", "Cover");
  kicker(s, "ON AN EMPTY UBUNTU 26.04 SERVER WITH /dev/kvm", 0.6, 1.75, 7.6);
  card(s, 0.6, 3.6, 7.3, 0.9, "Commands");
  txt(s, [{ text: "git clone https://github.com/LSUDOKO/nine-lives", options: { breakLine: true } }, { text: "cd nine-lives && ./try" }],
    { x: 0.85, y: 3.68, w: 6.8, h: 0.74, fontSize: 15, fontFace: MONO, valign: "middle" });
  s.addText([
    { text: "github.com/LSUDOKO/nine-lives", options: { breakLine: true, color: BONE } },
    { text: "nine-lives.adoranto737.workers.dev", options: { breakLine: true, color: BONE } },
    { text: "The paper: docs/paper/nine-lives.pdf" },
  ], { placeholder: "body" });
}

pres.writeFile({ fileName: OUT }).then(() => applyTheme(OUT, THEME)).then(() => console.log("wrote", OUT));
