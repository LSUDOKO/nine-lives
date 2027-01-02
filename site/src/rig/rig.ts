import { PARTS, PLAYS, STATES, type Part, type StateName } from "./states.ts";

/** Shows one state of the open server: the picture, the names on it, and the client's screen. */
export function show(rig: HTMLElement, name: StateName) {
  const state = STATES[name];
  rig.dataset.state = name;
  for (const img of rig.querySelectorAll<HTMLImageElement>("[data-picture]")) {
    // The last picture stays under the new one until that has faded in.
    const on = img.dataset.picture === state.picture;
    img.classList.toggle("was", !on && img.classList.contains("on"));
    img.classList.toggle("on", on);
  }
  const out: readonly Part[] = state.out;
  for (const part of PARTS) {
    const flag = rig.querySelector<HTMLElement>(`[data-flag="${part}"]`)!;
    flag.classList.toggle("out", out.includes(part));
    flag.classList.toggle("hot", state.hot === part);
    flag.hidden = !state.parts[part];
    flag.querySelector("span")!.textContent = state.parts[part];
  }
  rig.querySelector(".screen")!.textContent = state.screen;
}

/** Plays a kill on the picture when one of the buttons is pressed. */
export function playButtons(root: HTMLElement) {
  const rig = root.querySelector<HTMLElement>("[data-rig]")!;
  const say = root.querySelector<HTMLElement>("[data-say]")!;
  let timer = 0;
  const step = (play: keyof typeof PLAYS, i: number) => {
    const [name, ms] = PLAYS[play][i]!;
    show(rig, name);
    say.textContent = STATES[name].say;
    if (i + 1 < PLAYS[play].length) timer = window.setTimeout(step, ms, play, i + 1);
  };
  for (const button of root.querySelectorAll<HTMLButtonElement>("[data-play]")) {
    button.addEventListener("click", () => {
      clearTimeout(timer);
      step(button.dataset.play as keyof typeof PLAYS, 0);
    });
  }
}

/** Lets the picture follow the reading: the last step above the line is the one it shows. */
export function followSteps(root: HTMLElement) {
  const rig = root.querySelector<HTMLElement>("[data-rig]")!;
  const steps = [...root.querySelectorAll<HTMLElement>("[data-step]")];
  let shown = steps[0]!;
  const follow = () => {
    const at = steps.findLast((step) => step.getBoundingClientRect().top < innerHeight * 0.62) ?? steps[0]!;
    if (at === shown) return;
    shown = at;
    for (const step of steps) step.classList.toggle("on", step === at);
    show(rig, at.dataset.step as StateName);
  };
  addEventListener("scroll", follow, { passive: true });
  follow();
}
