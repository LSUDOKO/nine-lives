export const SITE_URL = "https://nine-lives.adoranto737.workers.dev";
export const REPO_URL = "https://github.com/LSUDOKO/nine-lives";

export type Page = { file: string; path: string; nav: string | null; title: string; description: string };

export const PAGES: readonly Page[] = [
  {
    file: "index.html",
    path: "/",
    nav: null,
    title: "Nine Lives: a virtax machine that outlives its monitor",
    description:
      "Nine Lives keeps a virtax microVM through a kill -9 of its own monitor process: same memory, same boot, same connections. Updates take the same path.",
  },
  {
    file: "runs.html",
    path: "/runs",
    nav: "Watch it die",
    title: "Watch it die: recorded runs of Nine Lives",
    description: "Replay the recorded kills, on stock virtax and on Nine Lives, next to what a client of the machine saw.",
  },
  {
    file: "how.html",
    path: "/how",
    nav: "How it works",
    title: "How Nine Lives works: the keeper, the journal, the handover",
    description:
      "What survives when a virtax monitor is killed, how the keeper starts a new one, and how this differs from planned live updates in QEMU, Orthus and Cloud Hypervisor.",
  },
  {
    file: "docs.html",
    path: "/docs",
    nav: "Docs",
    title: "Nine Lives docs: install, commands, limits, proof",
    description: "Install Nine Lives, run the commands, read its limits, and run the proof yourself.",
  },
  {
    file: "404.html",
    path: "/404",
    nav: null,
    title: "Page not found: Nine Lives",
    description: "There is no page at this address.",
  },
];
