import "./word-effects.css";

const missColors = ["#ffca82", "#ed9870", "#f9e4c3"];

/** A wobbly cross and a few dull sparks where a word was dropped on the wrong part. */
export function showMiss(root, x, y) {
  const effect = document.createElement("div");
  effect.className = "word-reaction";
  effect.addEventListener("animationend", (event) => {
    if (event.target === effect) effect.remove();
  });
  effect.style.left = Math.max(23, Math.min(root.clientWidth - 23, x)) + "px";
  effect.style.top = Math.max(23, Math.min(root.clientHeight - 23, y)) + "px";
  const mark = document.createElement("span");
  mark.className = "word-impact";
  mark.textContent = "×";
  effect.append(mark);
  for (let i = 0; i < 7; i++) {
    const angle = (i / 7) * 2 * Math.PI - Math.PI / 3;
    const reach = 28 + (i % 3) * 11;
    const piece = document.createElement("span");
    piece.className = "word-piece";
    piece.style.backgroundColor = missColors[i % missColors.length];
    piece.style.setProperty("--x", Math.cos(angle) * reach + "px");
    piece.style.setProperty("--y", Math.sin(angle) * reach - 10 + "px");
    piece.style.setProperty("--twist", (i % 2 ? -1 : 1) * (80 + i * 15) + "deg");
    piece.style.setProperty("--size", 7 + (i % 4) * 3 + "px");
    piece.style.setProperty("--delay", (i % 3) * 29 + "ms");
    effect.append(piece);
  }
  root.append(effect);
}
