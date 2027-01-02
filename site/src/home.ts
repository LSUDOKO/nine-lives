import "./styles/rig.css";
import "./styles/home.css";
import { followSteps, playButtons } from "./rig/rig.ts";
import { updateSwitch } from "./ui/switch.ts";

const $ = (selector: string) => document.querySelector<HTMLElement>(selector)!;
const moving = !matchMedia("(prefers-reduced-motion: reduce)").matches;

playButtons($(".hero"));
followSteps($(".walk"));
updateSwitch($(".switch"), moving);

// A recording plays while it can be seen, and only for people who want motion.
if (moving) {
  const seen = new IntersectionObserver((entries) => {
    for (const { isIntersecting, target } of entries) {
      const film = target as HTMLVideoElement;
      if (isIntersecting) void film.play().catch(() => {});
      else film.pause();
    }
  }, { threshold: 0.4 });
  for (const film of document.querySelectorAll("video")) seen.observe(film);
}
