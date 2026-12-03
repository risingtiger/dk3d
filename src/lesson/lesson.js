import { Fx } from "../game/fx.js";
import { GameAudio } from "../game/game-audio.js";
import { WordLabels } from "../game/word-labels.js";
import { bindDialogs } from "../hud/dialogs.js";
import { Explorer } from "../hud/explorer.js";
import { PictureViews } from "../hud/picture-views.js";
import { FieldNotes } from "../hud/field-notes.js";
import { bindViewOptions } from "../hud/view-options.js";
import { routedLesson } from "../lessons.js";
import { createAnatomyState } from "./anatomy-state.js";
import { installAtlas } from "./atlas.js";
import { LayerAdvance } from "./layer-advance.js";

const $ = (id) => document.getElementById(id);

/**
 * One lesson's play screen: the specimen on its stage, the word game, the effects, and the layer
 * explorer. It owns the anatomy state and keeps every part of the screen in step with it.
 * The same lesson works for any kind of specimen; the stage says which tools apply.
 */
export class Lesson {
  constructor(lesson, specimen) {
    this.lesson = lesson;
    this.specimen = specimen;
    this.state = createAnatomyState(specimen);
    this.ready = false; // the stage has drawn its first frame
    this.playing = false; // the play screen is showing
    this.stage = new specimen.Stage($("stage"), specimen, {
      active: () => this.playing,
      draw: () => {
        this.words.draw();
        this.explorer.drawCamera(this.stage.camera);
      },
    });
    this.audio = new GameAudio(specimen.sounds);
    this.fx = new Fx($("fx"));
    this.notes = new FieldNotes(specimen.layers.flatMap((layer) => [layer, ...(layer.views ?? [])]));
    this.advance = new LayerAdvance(this);
    this.words = new WordLabels(this.stage, specimen.words, specimen.noun, this.audio, this.fx, () =>
      this.advance.update(),
    );
    this.pictureViews = new PictureViews(this);
    this.explorer = new Explorer(this);
    this.dialog = bindDialogs(specimen, this.stage.features);
    this.atlas = installAtlas(this);
    bindViewOptions(this.audio);
    this.bindNavigation();
    this.nameScreen();
  }

  /** Show the screen the address asks for, and follow it from now on. */
  start() {
    this.render();
    window.addEventListener("hashchange", () => this.showScreen());
    this.showScreen();
  }

  nameScreen() {
    const { name } = this.lesson;
    $("viewport").setAttribute("aria-label", name + " word game");
    $("poster").alt = "Illustrated " + name.toLowerCase();
    document.querySelector(".hud-species").textContent = name;
  }

  // ---------- State ----------

  /** A starting state that keeps the learner's choice of labels. */
  freshState() {
    return { ...createAnatomyState(this.specimen), labels: this.state.labels };
  }

  get pictureLayer() {
    if (this.specimen.kind !== "picture") return null;
    return this.specimen.layers.find(({ id }) => {
      const { visible, opacity } = this.state.layers[id];
      return visible && opacity > 0.001;
    });
  }

  async selectPictureView(id) {
    if (!this.ready || this.advance.changing || id === this.state.pictureView) return;
    const layer = this.pictureLayer;
    const next = layer?.views.find((view) => view.id === id);
    if (id !== null && !next) throw RangeError("Unknown picture view " + id);
    const interrupted = this.stage.cancelTravel?.();
    this.fx.clear();
    this.audio.stopCues();
    const before = this.stage.activeView;
    const apply = () => {
      this.state.pictureView = id;
      this.notes.showLayer(id ?? layer?.id);
      this.render();
    };
    if (next?.kind === "zoom") this.returnView = before?.kind === "cutaway" ? before.id : null;
    const trip = Symbol();
    this.traveling = trip;
    this.stage.controls.enabled = false;
    try {
      await this.stage.travel(next, interrupted, apply, (cue, offset, when) =>
        this.audio.play(cue, { offset, when, pitch: 0 }));
    } finally {
      if (this.traveling === trip) {
        this.stage.controls.enabled = true;
        this.traveling = false;
        this.render();
      }
    }
  }

  render() {
    this.explorer.render();
    this.syncStage();
  }

  syncStage() {
    if (this.state.pictureView && !this.pictureLayer?.views.some((v) => v.id === this.state.pictureView)) {
      this.state.pictureView = null;
      this.notes.showLayer(this.pictureLayer?.id);
    }
    if (this.ready) this.stage.update(this.state);
    const { labels, mode } = this.state;
    this.words.update(
      this.playing && this.ready && !this.advance.changing && !this.traveling && labels && mode === "whole",
    );
  }

  leaveFocus() {
    if (!this.state.isolated) return;
    this.state.isolated = null;
    if (this.ready) this.stage.unfocus();
  }

  isolate(part) {
    if (!this.ready) return;
    if (part === null || this.state.isolated === part) {
      this.leaveFocus();
    } else {
      this.state.isolated = part;
      this.stage.focus(part);
      this.notes.showLayer(this.specimen.layers.find((layer) => part in layer.parts)?.id);
    }
    this.render();
  }

  setMode(mode) {
    this.leaveFocus();
    this.state.mode = mode;
    this.render();
  }

  toggleLabels() {
    this.state.labels = !this.state.labels;
    this.render();
  }

  fit() {
    if (!this.ready) return;
    this.leaveFocus();
    this.stage.fit();
    this.render();
  }

  /** Clear the words and rows before the state starts over. */
  restart() {
    this.words.reset();
    this.explorer.collapse();
    this.notes.show(0);
  }

  reset() {
    this.audio.stopCues();
    this.stage.cancelTravel?.();
    this.advance.end();
    this.leaveFocus();
    this.restart();
    this.state = this.freshState();
    this.render();
  }

  // ---------- Loading ----------

  loadStage() {
    const loading = $("loading");
    $("poster").src = this.specimen.poster;
    loading.textContent = "Loading…";
    const progress = (fraction) => {
      loading.textContent = `${this.stage.loadingLabel} · ${Math.round(100 * fraction)}%`;
    };
    return this.stage.load(progress).then(
      (backend) => {
        $("poster").hidden = true;
        this.ready = true;
        loading.textContent = "";
        $("renderer-state").textContent = backend + " renderer";
        this.render();
        return true;
      },
      (error) => {
        this.ready = false;
        this.words.update(false);
        console.error("Specimen stage failed", error);
        $("renderer-state").textContent = "Still illustration";
        loading.innerHTML = 'Interactive view unavailable. <button id="retry">Retry</button>';
        $("retry").onclick = () => location.reload();
        document
          .querySelectorAll(".camera-tools button,.inspector button,.inspector input,.inspector select,#labels")
          .forEach((el) => (el.disabled = true));
        $("poster").hidden = false;
        return false;
      },
    );
  }

  // ---------- Screens ----------

  bindNavigation() {
    const { href, settingsHref } = this.lesson;
    this.hud = $("layer-hud");
    this.goHome = $("go-home");
    this.openButton = $("open-explorer");
    this.goHome.onclick = () => {
      location.hash = "";
    };
    this.openButton.onclick = () => {
      history.replaceState(history.state, "", settingsHref);
      this.showScreen();
    };
    const close = () => {
      history.replaceState(history.state, "", href);
      this.showScreen();
    };
    $("close-explorer").onclick = close;
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !event.defaultPrevented && this.hud.open && !this.dialog.open) {
        event.preventDefault();
        close();
      }
    });
  }

  showScreen() {
    // A document owns one GPU atlas. Release it on a species change so
    // large previously visited models do not accumulate in tablet memory.
    const next = routedLesson();
    if (next && next.id !== this.lesson.id) {
      location.reload();
      return;
    }
    const { hud, dialog } = this;
    const wasPlaying = this.playing;
    const settings = location.hash === this.lesson.settingsHref;
    this.playing = settings || location.hash === this.lesson.href;
    $("home-screen").hidden = this.playing;
    $("viewport").hidden = !this.playing;
    this.openButton.setAttribute("aria-expanded", settings);

    if (!this.playing) {
      if (dialog.open) dialog.close();
      if (hud.open) hud.close();
      this.stage.cancelTravel?.();
      this.advance.end();
      this.words.update(false);
      this.audio.music.pause();
      this.audio.stopCues();
      this.fx.clear();
      if (wasPlaying) $("home-heading").focus({ preventScroll: true });
      return;
    }

    this.atlas.ready ??= this.loadStage();
    if (this.ready && !wasPlaying) this.stage.resize();
    this.syncStage();
    if (settings) {
      if (!hud.open) hud.show();
    } else {
      if (dialog.open) dialog.close();
      const returnFocus = hud.open ? this.openButton : this.goHome;
      if (hud.open) hud.close();
      returnFocus.focus({ preventScroll: true });
    }
  }
}
