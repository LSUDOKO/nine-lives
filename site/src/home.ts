import "./styles/home.css";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import type { LifeScene } from "./scene/scene.ts";
import { STEPS } from "./scene/sequence.ts";
import { updateSwitch } from "./ui/switch.ts";
import { drawThread } from "./ui/thread.ts";

gsap.registerPlugin(ScrollTrigger);

const $ = <T extends Element = HTMLElement>(selector: string) => document.querySelector<T>(selector)!;
const moving = !matchMedia("(prefers-reduced-motion: reduce)").matches;

function killButton(life: LifeScene, hero: { k: number }) {
  const button = $<HTMLButtonElement>("[data-kill]");
  const status = $(".status");
  const section = $(".hero");
  let kills = 0;
  let busy = false;

  const kill = () => {
    if (busy) return;
    busy = true;
    kills++;
    button.setAttribute("aria-disabled", "true");
    status.textContent = "Monitor killed. The machine stands still.";
    gsap.timeline({
      onComplete: () => {
        life.active = (life.active + 1) % 9;
        hero.k = 0;
        busy = false;
        button.removeAttribute("aria-disabled");
        status.textContent = `Killed ${kills === 1 ? "once" : `${kills} times`} in this animation. Same machine.`;
      },
    })
      .fromTo(hero, { k: 1 }, { k: 2, duration: 0.55, ease: "none" })
      .to(hero, { k: 4, duration: 1, ease: "none" })
      .to(hero, { k: 5, duration: 0.8, ease: "none" })
      .to(hero, { k: STEPS, duration: 1, ease: "none" });
  };

  button.addEventListener("click", kill);
  section.addEventListener("click", (e) => {
    if ((e.target as Element).closest("a, button")) return;
    if (life.isOnActiveLamp(e.clientX, e.clientY)) kill();
  });
  section.addEventListener("pointermove", (e) => {
    section.style.cursor = !(e.target as Element).closest("a, button, p") && life.isOnActiveLamp(e.clientX, e.clientY) ? "pointer" : "";
  });
}

function scrollStory(life: LifeScene) {
  const hero = { k: 0 };
  const walk = { k: 0.35 };
  const steps = [...document.querySelectorAll<HTMLElement>(".steps li")];
  const rail = [...document.querySelectorAll<HTMLElement>(".rail i")];
  let shown = -1;

  const show = (k: number) => {
    const at = Math.min(STEPS - 1, Math.floor(k));
    rail.forEach((tick, i) => tick.style.setProperty("--fill", String(Math.min(1, Math.max(0, k - i)))));
    if (at === shown) return;
    shown = at;
    steps.forEach((step, i) => {
      step.classList.toggle("on", i === at);
      step.classList.toggle("gone", i < at);
    });
  };
  show(walk.k);

  // One number for each stretch of the page. The view is worked out from all of them, so a jump
  // over several stretches ends in the same place as a slow scroll.
  const scroll = { toStock: 0, lost: 0, toWalk: 0 };
  const scrub = (key: keyof typeof scroll, ease: string, trigger: string, start: string, end: string) =>
    gsap.to(scroll, { [key]: 1, ease, scrollTrigger: { trigger, start, end, scrub: 0.5 } });
  scrub("toStock", "power1.inOut", ".stock", "top bottom", "top top");
  scrub("lost", "none", ".stock", "top top", "top -60%");
  scrub("toWalk", "power1.inOut", ".walk", "top 95%", "top top");

  // The lamps glow where text scrolls in, so text shows once it is above them.
  const reveal = (element: Element, trigger: Element | string, start: string, end: string) =>
    gsap.from(element, { opacity: 0, ease: "none", scrollTrigger: { trigger, start, end, scrub: true } });
  for (const text of document.querySelectorAll(".stock-text > *")) reveal(text, text, "bottom 66%", "bottom 52%");
  reveal($(".walk-view"), ".walk", "top 40%", "top 8%");

  const walking = gsap.to(walk, {
    k: STEPS,
    ease: "none",
    onUpdate: () => show(walk.k),
    scrollTrigger: { trigger: ".walk", start: "top top", end: "bottom bottom", scrub: 0.5 },
  }).scrollTrigger!;

  gsap.ticker.add(() => {
    life.view.shot = scroll.toStock + scroll.toWalk;
    life.view.lost = scroll.lost * (1 - scroll.toWalk);
    life.view.k = walking.progress > 0 ? walk.k : hero.k;
  });
  killButton(life, hero);
}

async function startScene() {
  const canvas = $<HTMLCanvasElement>(".stage-view canvas");
  const { LifeScene } = await import("./scene/scene.ts");
  await document.fonts.ready;
  const life = new LifeScene(canvas);
  const bent = life.bendHeading($(".hero h1"));
  await life.prepare();
  $(".hero h1").classList.toggle("in-scene", bent);
  document.documentElement.classList.add("ready");
  scrollStory(life);
  let near = false;
  const run = () => (near && !document.hidden ? life.start() : life.stop());
  new IntersectionObserver(([entry]) => {
    near = !!entry?.isIntersecting;
    run();
  }).observe(canvas);
  document.addEventListener("visibilitychange", run);
  if (import.meta.env.DEV) Object.assign(window, { life });
}

updateSwitch($(".switch"), moving);
const idle = new Promise<void>((done) => {
  if (document.readyState === "complete") done();
  else addEventListener("load", () => done(), { once: true });
});
await idle;
let scene = false;
if (moving && document.createElement("canvas").getContext("webgl2")) {
  scene = await startScene().then(() => true).catch((error: unknown) => {
    document.documentElement.classList.remove("ready");
    $(".hero h1").classList.remove("in-scene");
    console.warn("The 3D scene did not start. The page shows a still picture.", error);
    return false;
  });
}
document.documentElement.classList.toggle("still", !scene);
drawThread($("[data-thread]"), moving);
ScrollTrigger.refresh();
