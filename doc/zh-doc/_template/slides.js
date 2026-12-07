const slides = [...document.querySelectorAll("main > section")];
const previous = document.querySelector("#previous");
const next = document.querySelector("#next");
const page = document.querySelector("#page");
let current = 0;

function pageFromUrl() {
  const match = /^#page=(\d+)$/.exec(location.hash);
  return match ? Number(match[1]) - 1 : 0;
}

function show(index, updateUrl = true) {
  current = Math.max(0, Math.min(slides.length - 1, index));
  slides.forEach((slide, position) => { slide.hidden = position !== current; });
  page.textContent = `${current + 1} / ${slides.length}`;
  if (updateUrl) {
    const url = new URL(location.href);
    url.hash = "page=" + (current + 1);
    history.replaceState(null, "", url.href);
  }
  previous.disabled = current === 0;
  next.disabled = current === slides.length - 1;
}

previous.onclick = () => show(current - 1);
next.onclick = () => show(current + 1);
document.querySelector("#print").onclick = () => window.print();
document.addEventListener("keydown", (event) => {
  if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  const target = {
    ArrowLeft: current - 1, PageUp: current - 1,
    ArrowRight: current + 1, PageDown: current + 1,
    Home: 0, End: slides.length - 1
  }[event.key];
  if (typeof target !== "number") return;
  event.preventDefault();
  show(target);
});
window.addEventListener("hashchange", () => show(pageFromUrl(), false));
show(pageFromUrl(), false);
