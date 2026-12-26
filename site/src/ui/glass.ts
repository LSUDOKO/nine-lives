/** Lets the highlight on each piece of glass follow the pointer. One listener for the page. */
export function followPointer() {
  if (!matchMedia("(hover: hover)").matches) return;
  document.addEventListener(
    "pointermove",
    (e) => {
      const glass = (e.target as Element | null)?.closest<HTMLElement>(".glass");
      if (!glass) return;
      const box = glass.getBoundingClientRect();
      glass.style.setProperty("--gx", `${((e.clientX - box.left) / box.width) * 100}%`);
      glass.style.setProperty("--gy", `${((e.clientY - box.top) / box.height) * 100}%`);
    },
    { passive: true },
  );
}
