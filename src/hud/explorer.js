import { Quaternion, Vector3 } from "three/webgpu";
import { renderLayerList } from "./layer-list.js";

const $ = (id) => document.getElementById(id);
const axes = [new Vector3(1, 0, 0), new Vector3(0, 0, 1), new Vector3(0, 1, 0)];
const gestures = {
  orbit: "Drag to rotate. Pinch or scroll to zoom. Pan with two fingers or a right drag.",
  flat: "Drag to move the picture. Pinch or scroll to zoom.",
};

/**
 * The layer explorer: the layer rows, the dissection mode and cutaway window, and the camera tools.
 * It shows only the tools the lesson's stage supports, keeps which row is open, and passes every
 * choice to the lesson.
 */
export class Explorer {
  constructor(lesson) {
    this.lesson = lesson;
    this.features = lesson.stage.features;
    this.expanded = null; // the layer row that is open
    this.selected = null; // the part row that is open
    this.list = $("layer-list");
    this.axisPaths = document.querySelectorAll(".axis path");
    this.axisLabels = document.querySelectorAll(".axis text");
    if (lesson.specimen.layers.some((layer) => layer.views?.length)) {
      const single = lesson.specimen.layers.length === 1;
      $("explorer-title").textContent = "Picture explorer";
      $("open-explorer").setAttribute("aria-label", "Picture explorer");
      $("open-explorer").title = "Picture explorer";
      $("close-explorer").setAttribute("aria-label", "Close picture explorer");
      document.querySelector(".systems-head h3").textContent = "Picture layers";
      document.querySelector(".systems-head").hidden = single;
      this.list.hidden = single;
      document.querySelector(".inspector").setAttribute("aria-label", "Picture controls");
      $("reset").lastChild.textContent = "Reset picture";
    }
    if (this.features.cutaway) {
      const targets = lesson.specimen.layers.filter(layer => layer.id !== "skin");
      $("reveal").replaceChildren(...targets.map(layer => new Option(layer.name, layer.id)));
    }
    this.showFeatures();
    this.bindLayers();
    this.bindCutaway();
    this.bindCamera();
    $("labels").onclick = () => lesson.toggleLabels();
    $("reset").onclick = () => lesson.reset();
    $("focus-badge").querySelector("button").onclick = () => lesson.isolate(null);
    $("section-axis").textContent = lesson.specimen.sectionLabel ?? "";
  }

  showFeatures() {
    const { orbit, cutaway } = this.features;
    document.querySelector(".mode-section").hidden = !cutaway;
    document.querySelector(".orbit-tools").hidden = !orbit;
    document.querySelector(".axis").hidden = !orbit;
    document.querySelector(".gestures").textContent = orbit ? gestures.orbit : gestures.flat;
  }

  /** Close any open rows, as when the lesson starts over. */
  collapse() {
    this.expanded = this.selected = null;
  }

  render() {
    const { specimen, state, ready } = this.lesson;
    const shown = specimen.layers.filter((layer) => state.layers[layer.id].visible).length;
    $("layer-count").textContent = `${shown} / ${specimen.layers.length} on`;
    this.list.innerHTML = renderLayerList({
      specimen,
      state,
      features: this.features,
      expanded: this.expanded,
      selected: this.selected,
    });
    const cutaway = state.mode === "cutaway";
    $("cut-options").hidden = !cutaway;
    $("whole").setAttribute("aria-pressed", !cutaway);
    $("cutaway").setAttribute("aria-pressed", cutaway);
    $("cut-position").value = state.position;
    $("cut-width").value = state.width;
    $("reveal").value = state.reveal;
    $("position-value").textContent = state.position + "%";
    $("width-value").textContent = state.width + "%";
    const labels = $("labels");
    labels.disabled = !ready || cutaway;
    labels.setAttribute("aria-pressed", state.labels && !cutaway);
    labels.title = cutaway ? "Labels are off in cutaway." : "";
    const badge = $("focus-badge");
    badge.hidden = !state.isolated;
    badge.firstElementChild.textContent = state.isolated
      ? "Isolated · " + this.partLabel(state.isolated)
      : "";
  }

  partLabel(part) {
    return this.lesson.specimen.layers.find((layer) => part in layer.parts)?.parts[part] ?? part;
  }

  bindLayers() {
    const lesson = this.lesson;
    this.list.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-action]");
      if (!button) return;
      const { id, action } = button.dataset;
      switch (action) {
        case "expand":
          this.expanded = this.expanded === id ? null : id;
          this.selected = null;
          if (this.expanded) lesson.notes.showLayer(id);
          break;
        case "select":
          this.selected = this.selected === id ? null : id;
          break;
        case "layer":
          lesson.leaveFocus();
          lesson.state.layers[id].visible = !lesson.state.layers[id].visible;
          break;
        case "part":
          lesson.leaveFocus();
          lesson.state.parts[id].visible = !lesson.state.parts[id].visible;
          break;
        case "isolate":
          lesson.isolate(id);
          return;
      }
      lesson.render();
      // Replacing a row should retain keyboard focus on the same control.
      this.list
        .querySelector(`[data-action="${action}"][data-id="${id}"]`)
        ?.focus({ preventScroll: true });
    });
    this.list.addEventListener("input", (event) => {
      const range = event.target;
      if (!range.dataset.range) return;
      lesson.leaveFocus();
      lesson.state[range.dataset.range][range.dataset.id].opacity = Number(range.value) / 100;
      range.previousElementSibling.textContent = range.value + "%";
      $("focus-badge").hidden = true;
      lesson.syncStage();
    });
  }

  bindCutaway() {
    const lesson = this.lesson;
    const set = (changes) => {
      lesson.leaveFocus();
      Object.assign(lesson.state, changes);
      lesson.render();
    };
    $("whole").onclick = () => lesson.setMode("whole");
    $("cutaway").onclick = () => lesson.setMode("cutaway");
    $("cut-position").oninput = (e) => set({ position: Number(e.target.value) });
    $("cut-width").oninput = (e) => set({ width: Number(e.target.value) });
    $("reveal").onchange = (e) => set({ reveal: e.target.value });
    $("frame-opening").onclick = () => {
      if (lesson.ready) lesson.stage.frameOpening(lesson.state.position, lesson.state.width);
    };
  }

  bindCamera() {
    const lesson = this.lesson;
    for (const mode of ["orbit", "pan"]) $(mode).onclick = () => this.setDragAction(mode);
    $("fit").onclick = () => lesson.fit();
    $("zoom-in").onclick = () => lesson.ready && lesson.stage.zoomBy(1.28);
    $("zoom-out").onclick = () => lesson.ready && lesson.stage.zoomBy(1 / 1.28);
  }

  setDragAction(mode) {
    for (const id of ["pan", "orbit"]) {
      $(id).classList.toggle("active", id === mode);
      $(id).setAttribute("aria-pressed", id === mode);
    }
    if (this.lesson.ready) this.lesson.stage.action(mode);
  }

  /** Follow the camera with the zoom readout and the axis gizmo. */
  drawCamera(camera) {
    $("zoom").textContent = Math.round(camera.zoom * 100) + "%";
    if (!this.features.orbit) return;
    const toView = new Quaternion().copy(camera.quaternion).invert();
    axes.forEach((axis, i) => {
      const v = axis.clone().applyQuaternion(toView);
      this.axisPaths[i].setAttribute("d", `M25 29L${25 + 19 * v.x} ${29 - 19 * v.y}`);
      this.axisLabels[i].setAttribute("x", 25 + 25 * v.x - 2);
      this.axisLabels[i].setAttribute("y", 29 - 25 * v.y + 2);
    });
  }
}
