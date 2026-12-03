import { hasDeeperLayer } from "./anatomy-state.js";

const TRANSITION_SECONDS = 5; // how long the picture-to-picture transition lasts
const TRANSITION_TILE_ROWS = 56; // how many rows of orbs the picture breaks into
const $ = (id) => document.getElementById(id);
const frames = (count) =>
  new Promise((resolve) => {
    const step = () => (count-- > 0 ? requestAnimationFrame(step) : resolve());
    step();
  });

/**
 * The **Next** button and the finale. Once every word of a layer is in place, the words blur away
 * and the specimen breaks into little orbs that settle as the next layer down. After the last
 * layer, **Play again** starts over from the outside.
 */
export class LayerAdvance {
  constructor(lesson) {
    this.lesson = lesson;
    this.changing = false; // the words are clearing or the picture is changing
    this.change = 0; // bumps to call off a change that is under way
    this.next = $("next-layer");
    this.finale = $("finale");
    this.next.onclick = () => this.run(false);
    $("play-again").onclick = () => this.run(true);
    $("pick-animal").onclick = () => {
      location.hash = "";
    };
  }

  /** Show **Next** or the finale once the layer in view is done. */
  update() {
    const { specimen, state, stage, words } = this.lesson;
    this.lesson.pictureViews.render();
    const layer = this.lesson.pictureLayer;
    const scopes = layer?.views.length
      ? [layer, ...layer.views].filter((scope) => specimen.words[scope.id].length)
      : null;
    const complete = scopes
      ? words.layer && scopes.length > 0 && scopes.every((scope) => words.done.has(scope.id))
      : words.canAdvance;
    const open = !this.changing && !state.isolated && complete;
    const deeper = hasDeeperLayer(specimen, state, stage.topLayer);
    this.next.hidden = !open || !deeper;
    this.finale.hidden = !open || deeper;
  }

  /** Put the outermost layer away, or with `again`, start over from the outside. */
  async run(again) {
    const lesson = this.lesson;
    const { stage, fx, audio, words } = lesson;
    if (this.changing || (again ? this.finale.hidden : this.next.hidden)) return;
    const id = ++this.change;
    this.changing = true;
    this.update();
    audio.unlock();
    await words.clear();
    if (id !== this.change) return;

    const before = lesson.state;
    const after = again ? lesson.freshState() : structuredClone(before);
    if (!again) {
      after.layers[stage.topLayer].visible = false;
      if (after.pictureView) after.pictureView = null;
    }
    let done;
    if (fx.ready) {
      // Both pictures are taken from the same spot, so the camera holds still until the end.
      stage.frozen = true;
      const to = fx.snapshot(stage.capture(after));
      const from = fx.snapshot(stage.capture(before));
      done = fx.transition(from, to, TRANSITION_SECONDS, TRANSITION_TILE_ROWS);
      audio.transition(TRANSITION_SECONDS);
      // The orbs start as an exact copy, so the live view can slip out from under them.
      await frames(2);
      if (id !== this.change) return;
      stage.canvas.style.visibility = "hidden";
    }
    if (again) lesson.restart();
    lesson.state = after;
    lesson.render();
    await done;
    if (id !== this.change) return;
    this.end();
  }

  /** Finish or call off a change at once. */
  end() {
    this.change++;
    if (!this.changing) return;
    this.changing = false;
    const { stage, fx, words, ready } = this.lesson;
    stage.frozen = false;
    if (ready) stage.canvas.style.visibility = "";
    fx.finish();
    words.unclear();
    this.lesson.render();
  }
}
