import { gsap } from "gsap";

const SAY = {
  good: "The new monitor takes the machine and keeps it.",
  bad: "The new monitor fails. The keeper starts the old version again, and the machine goes on.",
};

/** The update panel: plays the way of the machine for a good and for a broken new version. */
export function updateSwitch(root: HTMLElement, moving: boolean) {
  const say = root.querySelector<HTMLElement>(".switch-say")!;
  const old = root.querySelector(".old .fire")!;
  const next = root.querySelector(".new .fire")!;
  const on = root.querySelector(".path-on")!;
  const back = root.querySelector(".path-back")!;
  const note = root.querySelector(".path-note")!;
  let timeline: gsap.core.Timeline | null = null;

  const play = (version: keyof typeof SAY) => {
    timeline?.kill();
    say.textContent = SAY[version];
    timeline = gsap.timeline()
      .set([on, back], { strokeDashoffset: 1 })
      .set([next, note], { opacity: 0 })
      .set(old, { opacity: 1 })
      .to(old, { opacity: 0, duration: 0.09 }, 0.45)
      .to(on, { strokeDashoffset: 0, duration: 0.7, ease: "power2.inOut" }, 0.75)
      .to(next, { opacity: 1, duration: 0.25 }, 1.4);
    if (version === "bad") {
      timeline
        .to(next, { opacity: 0.2, duration: 0.05, repeat: 3, yoyo: true }, 1.8)
        .to(next, { opacity: 0, duration: 0.06 }, 2.05)
        .to(back, { strokeDashoffset: 0, duration: 1.05, ease: "power2.inOut" }, 2.3)
        .to(note, { opacity: 1, duration: 0.3 }, 2.7)
        .to(old, { opacity: 1, duration: 0.25 }, 3.25);
    }
    if (!moving) timeline.progress(1);
  };

  root.addEventListener("change", (e) => play((e.target as HTMLInputElement).value as keyof typeof SAY));
  const seen = new IntersectionObserver(([entry]) => {
    if (!entry?.isIntersecting) return;
    seen.disconnect();
    play("good");
  }, { threshold: 0.6 });
  seen.observe(root);
}
