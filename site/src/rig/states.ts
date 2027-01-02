/* What the picture of the open server shows. The numbers on the laptop and the process ids are
   from two recordings of 1 January 2027: docs/media/kill.gif and docs/media/stock.gif. */
export const PARTS = ["machine", "monitor", "keeper", "next", "client"] as const;
export type Part = (typeof PARTS)[number];

type State = { picture: string; say: string; screen: string; parts: Record<Part, string>; out: readonly Part[]; hot: Part | null };

export const STATES = {
  run: {
    picture: "run",
    say: "The monitor runs the machine.",
    screen: "one connection\n1,547 answers in order",
    parts: { machine: "runs", monitor: "process 7474", keeper: "waits beside it", next: "not started", client: "one TCP connection" },
    out: ["next"],
    hot: "monitor",
  },
  killed: {
    picture: "killed",
    say: "The monitor is dead. The machine stands still, and its memory is whole.",
    screen: "one connection\nwaiting",
    parts: { machine: "stands still", monitor: "killed", keeper: "sees the death", next: "not started", client: "still connected" },
    out: ["monitor", "next"],
    hot: null,
  },
  held: {
    picture: "held",
    say: "The keeper holds the machine and reads its processors.",
    screen: "one connection\nwaiting",
    parts: { machine: "stands still", monitor: "gone", keeper: "holds the machine", next: "not started", client: "still connected" },
    out: ["monitor", "next"],
    hot: "keeper",
  },
  next: {
    picture: "next",
    say: "A new monitor starts and takes the machine over.",
    screen: "one connection\nwaiting",
    parts: { machine: "stands still", monitor: "gone", keeper: "hands it over", next: "process 7777", client: "still connected" },
    out: ["monitor"],
    hot: "next",
  },
  on: {
    picture: "on",
    say: "The same machine runs on. In this recording it stood still for 24.3 ms.",
    screen: "one connection\n2,298 answers in order",
    parts: { machine: "runs: same memory, same boot", monitor: "gone", keeper: "waits for the next death", next: "process 7777", client: "same TCP connection" },
    out: ["monitor"],
    hot: "next",
  },
  stock: {
    picture: "stock",
    say: "Stock virtax: one monitor, and nothing beside it.",
    screen: "one connection\n1,567 answers in order",
    parts: { machine: "runs", monitor: "process 6772", keeper: "", next: "", client: "one TCP connection" },
    out: ["keeper", "next"],
    hot: "monitor",
  },
  lost: {
    picture: "lost",
    say: "Stock virtax: the machine is gone with its monitor.",
    screen: "answer 1896 never came:\ntimed out",
    parts: { machine: "stopped, memory given back", monitor: "killed", keeper: "", next: "", client: "connection lost" },
    out: ["machine", "monitor", "keeper", "next", "client"],
    hot: null,
  },
} as const satisfies Record<string, State>;

export type StateName = keyof typeof STATES;
export const PICTURES = [...new Set(Object.values(STATES).map((s) => s.picture))];

/** The two plays: a state, and how long it stays on the page. Far slower than the real thing. */
export const PLAYS: Record<"nine" | "stock", readonly (readonly [StateName, number])[]> = {
  nine: [["run", 900], ["killed", 1900], ["held", 1900], ["next", 1700], ["on", 0]],
  stock: [["stock", 1300], ["lost", 0]],
};
