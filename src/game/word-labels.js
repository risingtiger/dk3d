import { showMiss } from "./word-effects.js";

const DRIFT_MS = 1000; // word floats to its label spot
const LINE_MS = 700; // connecting line draws itself
const CLEAR_MS = 1700; // words blur away, lines undraw
const POP = "cubic-bezier(0.3, 1.6, 0.5, 1)";

const directions = [
  [1, -1],
  [-1, -1],
  [1, 1],
  [-1, 1],
  [0, -1],
  [0, 1],
  [1, 0],
  [-1, 0],
];
const svg = (tag) => document.createElementNS("http://www.w3.org/2000/svg", tag);
const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * The word game: a deck of word cards for the outermost layer in view. A card dropped on its part
 * pins the word to the specimen with a line to the part. The stage decides what a drop hits (see
 * `Stage.match`), so the game plays the same on a 3D model and on stacked pictures.
 */
export class WordLabels {
  /**
   * @param {import("../stage/stage.js").Stage} stage
   * @param {Record<string, object[]>} layers Word cards by layer ID.
   * @param {string} noun What the learner drags words to, such as "snake".
   */
  constructor(stage, layers, noun, audio, fx, onchange) {
    this.stage = stage;
    this.instructions = `Drag a word to the ${noun}.`;
    this.layers = layers;
    this.audio = audio;
    this.fx = fx;
    this.onchange = onchange;
    this.pins = new Map();
    this.pending = [];
    this.done = new Set(); // layers whose every word has settled in place
    this.generation = 0; // bumps on reset, so pending animations stop
    this.root = document.querySelector("#word-game");
    this.deck = this.root.querySelector(".word-deck");
    this.front = this.deck.querySelector(".word-front");
    this.backs = [...this.deck.querySelectorAll(".word-back")].reverse();
    this.status = this.root.querySelector("#word-status");
    this.preview = document.querySelector(".word-drag");
    this.effects = document.querySelector("#word-effects");
    this.annotations = document.querySelector("#annotations");
    this.leader = this.annotations.querySelector(".leader");
    // Controls that words should not cover.
    this.controls = ["#go-home", "#open-explorer", "#focus-badge", "#word-game", "#next-layer", "#picture-views"].map(
      (selector) => document.querySelector(selector),
    );

    this.front.addEventListener("pointerdown", (event) => this.start(event));
    this.front.addEventListener("pointermove", (event) => this.move(event));
    this.front.addEventListener("pointerup", (event) => this.drop(event));
    for (const type of ["pointercancel", "lostpointercapture"])
      this.front.addEventListener(type, (event) => {
        if (event.pointerId === this.drag?.id) this.cancelDrag();
      });
  }

  /** Every word of the layer in view is in place, and the layer can be left behind. */
  get canAdvance() {
    return Boolean(this.layer) && this.done.has(this.layer);
  }

  isComplete(layer) {
    const cards = this.layers[layer] ?? [];
    return cards.length > 0 && cards.every((card) => this.pins.has(card));
  }

  update(enabled) {
    const layer = enabled ? (this.stage.wordScope ?? this.stage.topLayer) : null;
    const cards = (this.layers[layer] ?? []).filter((card) => this.stage.offers(card, layer));
    const pending = cards.filter((card) => !this.pins.has(card));
    const entering = layer !== this.layer;
    this.layerComplete = this.isComplete(layer);
    if (entering) this.effects.replaceChildren();
    if (entering || pending[0] !== this.pending[0] || !pending.length) {
      this.cancelDrag();
      this.status.textContent = pending.length
        ? this.instructions
        : this.layerComplete
          ? "You did it!"
          : "Show more parts for more words.";
    }
    this.layer = layer;
    this.pending = pending;
    this.root.hidden = cards.length === 0;
    this.deck.hidden = pending.length === 0;
    this.front.textContent = pending[0]?.word ?? "";
    this.backs.forEach((card, index) => {
      const next = pending[index + 1];
      card.textContent = next?.word ?? "";
      card.hidden = !next;
    });
    if (entering && pending.length)
      this.deck.animate(
        [
          { scale: 0.3, opacity: 0 },
          { scale: 1, opacity: 1 },
        ],
        { duration: 600, delay: 200, easing: POP, fill: "backwards" },
      );
    this.draw();
    this.onchange();
  }

  reset() {
    this.generation++;
    this.cancelDrag();
    this.effects.replaceChildren();
    for (const { chip, leader } of this.pins.values()) {
      chip.remove();
      leader.remove();
    }
    this.pins.clear();
    this.done.clear();
    this.status.textContent = this.instructions;
  }

  start(event) {
    if (
      !event.isPrimary ||
      event.button !== 0 ||
      this.drag ||
      !this.pending.length
    )
      return;
    this.cancelDrag();
    this.drag = { id: event.pointerId, x: event.clientX, y: event.clientY };
    this.front.setPointerCapture(event.pointerId);
    if (this.audio.enabled) this.audio.unlock();
  }

  move(event) {
    const drag = this.drag;
    if (event.pointerId !== drag?.id) return;
    if (!drag.moved) {
      if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < 5) return;
      drag.moved = true;
      this.status.textContent = this.instructions;
      this.deck.classList.add("is-dragging");
      this.preview.textContent = this.pending[0].word;
      this.preview.hidden = false;
      this.audio.pickup();
    }
    this.preview.style.left = event.clientX + "px";
    this.preview.style.top = event.clientY - 15 + "px";
  }

  drop(event) {
    if (event.pointerId !== this.drag?.id) return;
    this.move(event);
    if (!this.drag.moved) {
      this.cancelDrag();
      return;
    }
    this.drag = null;
    const card = this.pending[0];
    const onStage =
      document.elementFromPoint(event.clientX, event.clientY) === this.stage.canvas;
    const hit = onStage ? this.stage.match(card, this.layer, event) : null;
    if (hit) {
      const box = this.preview.getBoundingClientRect();
      const from = { x: box.left + box.width / 2, y: box.top + box.height / 2 };
      const points = hit.anchors.map((anchor) => this.stage.project(anchor)).filter(Boolean);
      this.audio.correct();
      for (const { x, y } of points.length ? points : [{ x: event.clientX, y: event.clientY }])
        this.fx.burst(x, y);
      this.addPin(card, hit, from);
      this.update(true);
      if (this.pending.length) this.status.textContent = "Nice!";
      this.settle(card);
      return;
    }
    this.status.textContent = "Try again.";
    // A word let go away from the specimen's stage just flies home.
    if (onStage) {
      showMiss(this.effects, event.clientX, event.clientY);
      this.audio.wrong();
    }
    this.snapBack(onStage);
  }

  snapBack(wrong) {
    // Measured without the lifted card's tilt, so it lands squarely on the stack.
    const to = this.front.getBoundingClientRect();
    const dx = to.left + to.width / 2 - parseFloat(this.preview.style.left);
    const dy =
      to.top +
      to.height / 2 -
      (parseFloat(this.preview.style.top) - this.preview.offsetHeight / 2);
    this.preview.classList.add("returning");
    const animation = this.preview.animate(
      [
        { translate: "0px 0px", rotate: "-6deg", scale: "1.08 0.82" },
        {
          offset: 0.24,
          translate: `${dx * 0.15}px ${dy * 0.15}px`,
          rotate: "9deg",
          scale: "0.96 1.06",
        },
        {
          offset: 0.84,
          translate: `${dx}px ${dy}px`,
          rotate: "-4deg",
          scale: "1.07 0.89",
        },
        { translate: `${dx}px ${dy}px`, rotate: "0deg", scale: "1" },
      ],
      { duration: 390, easing: "ease-out" },
    );
    this.returning = animation;
    animation.finished.then(
      () => {
        this.cancelDrag();
        if (!wrong) return;
        // Back in the stack, a word from the wrong part shakes its head.
        const easing = "ease-in-out";
        this.front.animate(
          [
            { rotate: "0deg", easing },
            { rotate: "-8deg", easing },
            { rotate: "7deg", easing },
            { rotate: "-5deg", easing },
            { rotate: "3deg", easing },
            { rotate: "0deg" },
          ],
          { duration: 500 },
        );
      },
      () => {},
    );
  }

  cancelDrag() {
    const drag = this.drag;
    this.drag = null;
    if (drag && this.front.hasPointerCapture(drag.id))
      this.front.releasePointerCapture(drag.id);
    this.returning?.cancel();
    this.returning = null;
    this.preview.hidden = true;
    this.preview.classList.remove("returning");
    this.deck.classList.remove("is-dragging");
  }

  /** A placed word with a line and a dot for each of the hit's anchors. */
  addPin(card, hit, from) {
    const chip = document.createElement("span");
    chip.className = "callout";
    chip.textContent = card.word;
    const leader = svg("g");
    const ends = hit.anchors.map(() => {
      const line = svg("path");
      const dot = svg("circle");
      line.setAttribute("pathLength", "1");
      dot.setAttribute("r", "3");
      leader.append(line, dot);
      return { line, dot };
    });
    this.leader.append(leader);
    this.annotations.append(chip);
    this.pins.set(card, { hit, layer: this.layer, chip, leader, ends, from });
  }

  // The word floats to its spot, its line draws itself, and the last word of a layer
  // sets off the celebration.
  async settle(card) {
    const generation = this.generation;
    const pin = this.pins.get(card);
    const layer = pin.layer;
    await wait(DRIFT_MS);
    if (generation !== this.generation) return;
    pin.lineReady = true;
    this.draw();
    if (!pin.chip.hidden && pin.at) this.fx.twinkle(pin.at.x, pin.at.y, 60);

    await wait(LINE_MS);
    if (
      generation !== this.generation ||
      this.done.has(layer) ||
      !this.isComplete(layer) ||
      [...this.pins.values()].some((p) => p.layer === layer && !p.lineReady)
    )
      return;
    this.done.add(layer);
    this.onchange();

    await wait(500);
    if (generation !== this.generation || this.layer !== layer) return;
    this.audio.celebrate();
    this.fx.grandCelebration();
  }

  /** The words blur away and their lines undraw, before the picture changes. */
  async clear() {
    this.cancelDrag();
    let index = 0;
    for (const pin of this.pins.values()) {
      if (pin.chip.hidden) continue;
      const fill = "forwards";
      const easing = "ease-in";
      pin.clearing = [
        pin.chip.animate(
          { translate: "0px -40px", scale: 1.25, filter: "blur(14px)", opacity: 0 },
          { duration: 1300, delay: 70 * index++, easing, fill },
        ),
        ...pin.ends.flatMap(({ line, dot }) => [
          line.animate({ strokeDashoffset: [0, 1] }, { duration: 1000, easing, fill }),
          dot.animate({ transform: "scale(0)" }, { duration: 500, easing, fill }),
        ]),
      ];
    }
    await wait(CLEAR_MS);
  }

  /** Bring back words that were clearing when the change was called off. */
  unclear() {
    for (const pin of this.pins.values()) {
      pin.clearing?.forEach((animation) => animation.cancel());
      pin.clearing = null;
    }
  }

  /** Place each word of the layer in view near its part, clear of controls and other words. */
  draw() {
    if (!this.pins.size) return;
    const width = this.annotations.clientWidth;
    const height = this.annotations.clientHeight;
    const occupied = this.controls.map((element) => element.getBoundingClientRect());
    const visible = [];
    for (const pin of this.pins.values()) {
      const points =
        pin.layer === this.layer && this.stage.shows(pin.hit)
          ? pin.hit.anchors.map((anchor) => this.stage.project(anchor))
          : [];
      const point = points.find(Boolean);
      pin.chip.hidden = !point;
      pin.leader.toggleAttribute("hidden", !point || !pin.lineReady);
      if (!point) {
        // Out of sight, a cleared word goes back to normal for its next visit.
        pin.clearing?.forEach((animation) => animation.cancel());
        pin.clearing = null;
        continue;
      }
      visible.push([pin, point, points]);
      for (const p of points)
        if (p) occupied.push({ left: p.x - 7, right: p.x + 7, top: p.y - 7, bottom: p.y + 7 });
    }
    for (const [pin, { x, y }, points] of visible) {
      const { chip } = pin;
      const halfWidth = chip.offsetWidth / 2;
      const halfHeight = chip.offsetHeight / 2;
      const left = 8 + halfWidth;
      const right = width - left;
      const top = 8 + halfHeight;
      const bottom = height - top;
      const free = ({ x, y }) =>
        occupied.every(
          (box) =>
            x + halfWidth + 4 <= box.left ||
            x - halfWidth - 4 >= box.right ||
            y + halfHeight + 4 <= box.top ||
            y - halfHeight - 4 >= box.bottom,
        );
      // A spot chosen for the word wins when it is in view and clear.
      const suggested = pin.hit.label && this.stage.project(pin.hit.label);
      let position =
        suggested &&
        [{ x: clamp(suggested.x, left, right), y: clamp(suggested.y, top, bottom) }].find(free);
      for (const gap of [23, 55, 95, 135]) {
        if (position) break;
        position = directions
          .map(([dx, dy]) => ({
            x: clamp(x + dx * (gap + halfWidth), left, right),
            y: clamp(y + dy * (gap + halfHeight), top, bottom),
          }))
          .find(free);
      }
      const { x: lx, y: ly } = position ?? { x, y };
      occupied.push({
        left: lx - halfWidth,
        right: lx + halfWidth,
        top: ly - halfHeight,
        bottom: ly + halfHeight,
      });
      pin.at = { x: lx, y: ly };
      chip.style.left = lx + "px";
      chip.style.top = ly + "px";
      pin.ends.forEach(({ line, dot }, i) => {
        const end = points[i];
        line.toggleAttribute("hidden", !end);
        dot.toggleAttribute("hidden", !end);
        if (!end) return;
        line.setAttribute("d", `M${lx},${ly}L${end.x + (lx - end.x) * 0.35},${ly}L${end.x},${end.y}`);
        dot.setAttribute("cx", end.x);
        dot.setAttribute("cy", end.y);
      });
      if (pin.from) {
        // Float over from where the word was let go.
        const easing = "cubic-bezier(0.35, 0, 0.2, 1)";
        chip.animate(
          [
            {
              translate: `${pin.from.x - lx}px ${pin.from.y - ly}px`,
              scale: 1.25,
              easing,
            },
            { translate: "0px 0px", scale: 1.12, offset: 0.6, easing },
            { translate: "0px 0px", scale: 1 },
          ],
          { duration: DRIFT_MS },
        );
        pin.from = null;
      }
      if (pin.lineReady && !pin.drawn) {
        pin.drawn = true;
        for (const { line, dot } of pin.ends) {
          line.animate({ strokeDashoffset: [1, 0] }, { duration: LINE_MS, easing: "ease-out" });
          dot.animate(
            { transform: ["scale(0)", "scale(1)"] },
            {
              duration: 400,
              delay: 550,
              easing: "cubic-bezier(0.3, 1.8, 0.5, 1)",
              fill: "backwards",
            },
          );
        }
      }
    }
  }
}
