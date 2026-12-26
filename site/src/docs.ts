import "./styles/docs.css";
import copyIcon from "./icons/copy.svg?raw";
import checkIcon from "./icons/check.svg?raw";

const drawn = (svg: string) => {
  const icon = new DOMParser().parseFromString(svg, "image/svg+xml").documentElement;
  icon.classList.add("icon");
  icon.setAttribute("aria-hidden", "true");
  return icon;
};

for (const pre of document.querySelectorAll<HTMLPreElement>(".doc pre")) {
  const box = document.createElement("div");
  const button = document.createElement("button");
  box.className = "code-box";
  button.className = "copy";
  button.type = "button";
  button.setAttribute("aria-label", "Copy");
  button.append(drawn(copyIcon), drawn(checkIcon));
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(pre.textContent ?? "");
    button.classList.add("done");
    button.setAttribute("aria-label", "Copied");
    setTimeout(() => {
      button.classList.remove("done");
      button.setAttribute("aria-label", "Copy");
    }, 1600);
  });
  pre.replaceWith(box);
  box.append(pre, button);
}

const links = [...document.querySelectorAll<HTMLAnchorElement>(".toc a")];
const seen = new IntersectionObserver((entries) => {
  for (const e of entries) {
    if (!e.isIntersecting) continue;
    for (const a of links) a.hash === `#${e.target.id}` ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current");
  }
}, { rootMargin: "-25% 0px -70% 0px" });
for (const section of document.querySelectorAll(".doc section")) seen.observe(section);
