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
  let inWalk = false;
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

  gsap.ticker.add(() => {
    life.view.k = inWalk ? walk.k : hero.k;
  });

  gsap.timeline({ scrollTrigger: { trigger: ".stock", start: "top bottom", end: "top top", scrub: 0.5 } })
    .fromTo(life.view, { shot: 0 }, { shot: 1, ease: "power1.inOut", immediateRender: false });
  gsap.timeline({ scrollTrigger: { trigger: ".stock", start: "top top", end: "top -60%", scrub: 0.5 } })
    .fromTo(life.view, { lost: 0 }, { lost: 1, ease: "none", immediateRender: false });
  gsap.timeline({ scrollTrigger: { trigger: ".walk", start: "top 95%", end: "top top", scrub: 0.5 } })
    .fromTo(life.view, { shot: 1 }, { shot: 2, ease: "power1.inOut", immediateRender: false }, 0)
    .fromTo(life.view, { lost: 1 }, { lost: 0, ease: "power2.out", immediateRender: false }, 0);
  gsap.fromTo(walk, { k: 0.35 }, {
    k: STEPS,
    ease: "none",
    immediateRender: false,
    onUpdate: () => show(walk.k),
    scrollTrigger: {
      trigger: ".walk",
      start: "top top",
      end: "bottom bottom",
      scrub: 0.5,
      onToggle: (self) => {
        if (self.isActive) inWalk = true;
        else if (self.progress === 0) inWalk = false;
      },
    },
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
