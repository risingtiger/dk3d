import racerCatalog from "../modeling/anatomy.json";
import lessons from "../modeling/lessons.json";
import racerLabels from "../modeling/reading-labels.json";
import { Fx } from "./fx.js";
import { GameAudio } from "./game-audio.js";
import { mountIcons, icon } from "./icons.js";
import { layerOrder, Viewer } from "./viewer.js";
import { WordLabels } from "./word-labels.js";

const $ = (id) => document.getElementById(id);
const routeLesson = () => lessons.find(
  (entry) => entry.href === location.hash || entry.settingsHref === location.hash,
);
const lesson = routeLesson() ?? lessons.find((entry) => entry.id === "blue-racer");
const specimenFiles = import.meta.glob("../modeling/*/{specimen,anatomy,reading-labels}.json", {
  eager: true,
  import: "default",
});
const file = (name) => specimenFiles[`../modeling/${lesson.id}/${name}.json`];
const specimen = file("specimen") ?? {
  rootId: "racer", model: "/models/blue-racer.glb", poster: "/models/blue-racer.png",
  swatches: "/models/", cameraTarget: [0, 0.73, 0], cameraOffset: [-1.91, 14.08, 10.83],
  frameWidth: 10.85, frameHeight: 5, openingParts: ["dorsal_scales", "ventral_scutes", "head_shields"],
};
const catalog = file("anatomy") ?? racerCatalog;
const readingLabels = file("reading-labels") ?? racerLabels;
$("viewport").setAttribute("aria-label", lesson.name + " word game");
$("poster").alt = "Illustrated " + lesson.name.toLowerCase();
document.querySelector(".hud-species").textContent = lesson.name;
const labels = Object.assign({}, ...catalog.map((l) => l.parts));
const owner = Object.fromEntries(
  catalog.flatMap((l) => Object.keys(l.parts).map((id) => [id, l.id])),
);
const orderedLayers = layerOrder.map((id) =>
  catalog.find((layer) => layer.id === id),
);
function newState() {
  return {
    layers: Object.fromEntries(
      catalog.map((l) => [l.id, { visible: true, opacity: 1 }]),
    ),
    parts: Object.fromEntries(
      Object.keys(labels).map((p) => [p, { visible: true, opacity: 1 }]),
    ),
    mode: "whole",
    reveal: "organs",
    position: 25,
    width: 14,
    isolated: null,
    labels: readingLabels.enabled,
  };
}
let state = newState(),
  expanded = null,
  selected = null,
  ready = false,
  playing = false,
  note = 0;
const notes = specimen.notes ?? [
  "A blue racer has smooth, overlapping scales. Broad belly plates, called scutes, help it grip the ground.",
  "Muscles on opposite sides shorten in turn, bending the body into the curves that carry a snake forward.",
  "The spinal cord runs through a tunnel in the backbone. Paired nerves branch out along the body.",
  "The right lung stretches lengthwise through the narrow body. Its front portion exchanges gases, and the rear forms an air sac.",
  "Each pair of ribs attaches to a vertebra. The ribs have free ends, leaving room for the body to expand.",
];
function showNote(i) {
  note = (i + notes.length) % notes.length;
  $("note-page").textContent = String(note + 1).padStart(2, "0") + " / 05";
  $("note-text").textContent = notes[note];
}

for (const lesson of lessons) {
  const card = $("lesson-card").content.cloneNode(true);
  const play = card.querySelector(".lesson-play");
  play.href = lesson.href;
  play.setAttribute("aria-label", "Play " + lesson.name);
  card.querySelector("img").src = lesson.image;
  card.querySelector(".lesson-kind").textContent = lesson.kind;
  card.querySelector(".lesson-name").textContent = lesson.name;
  const settings = card.querySelector(".lesson-settings");
  if (lesson.settingsHref) {
    settings.href = lesson.settingsHref;
    settings.setAttribute("aria-label", "Layers and sound for " + lesson.name);
  } else {
    settings.remove();
  }
  $("lesson-list").append(card);
}
mountIcons();
showNote(0);
const viewer = new Viewer($("stage"), { ...specimen, name: lesson.name, kind: lesson.kind }, {
  active() {
    return playing;
  },
  progress(e) {
    if (e.lengthComputable)
      $("loading").textContent =
        "Loading model · " + Math.round((100 * e.loaded) / e.total) + "%";
  },
  loaded(backend) {
    ready = true;
    $("loading").textContent = "";
    $("renderer-state").textContent = backend + " renderer";
    render();
  },
  zoom(percent) {
    $("zoom").textContent = percent + "%";
  },
  draw() {
    wordLabels.draw();
  },
});
const audio = new GameAudio();
const fx = new Fx($("fx"));
const wordLabels = new WordLabels(
  viewer,
  readingLabels.layers,
  audio,
  fx,
  updateAdvance,
);

function toggleButton(kind, id, visible, label) {
  return (
    '<button class="eye" data-action="' +
    kind +
    '" data-id="' +
    id +
    '" aria-label="' +
    (visible ? "Hide " : "Show ") +
    label +
    '" aria-pressed="' +
    visible +
    '" title="' +
    (visible ? "Hide " : "Show ") +
    label +
    '">' +
    icon(visible ? "eye" : "eyeOff") +
    "</button>"
  );
}
function slider(kind, id, value, label) {
  const p = Math.round(100 * value);
  return (
    '<label class="range-label">' +
    label +
    "<output>" +
    p +
    '%</output><input aria-label="' +
    label +
    " for " +
    id +
    '" type="range" min="0" max="100" value="' +
    p +
    '" data-range="' +
    kind +
    '" data-id="' +
    id +
    '"></label>'
  );
}
function renderLayers() {
  $("layer-count").textContent =
    catalog.filter((l) => state.layers[l.id].visible).length + " / 5 on";
  $("layer-list").innerHTML = orderedLayers
    .map((layer) => {
      const l = state.layers[layer.id],
        isOpen = expanded === layer.id,
        entries = Object.entries(layer.parts);
      const detail = !isOpen
        ? ""
        : '<div class="layer-content">' +
          slider("layers", layer.id, l.opacity, "Layer opacity") +
          entries
            .map(([part, label]) => {
              const p = state.parts[part],
                active = part === selected;
              return (
                '<div class="part-row ' +
                (active ? "selected" : "") +
                '"><button class="part" data-action="select" data-id="' +
                part +
                '" aria-expanded="' +
                active +
                '">' +
                label +
                "</button>" +
                toggleButton("part", part, p.visible, label) +
                "</div>" +
                (active
                  ? '<div class="part-details">' +
                    slider("parts", part, p.opacity, "Part opacity") +
                    '<button class="focus-btn" data-action="isolate" data-id="' +
                    part +
                    '">' +
                    icon("target") +
                    (state.isolated === part
                      ? "Return to specimen"
                      : "Isolate &amp; focus") +
                    "</button></div>"
                  : "")
              );
            })
            .join("") +
          "</div>";
      return (
        '<div class="layer ' +
        (isOpen ? "open " : "") +
        (l.visible ? "" : "hidden-layer") +
        '" style="--color:' +
        layer.color +
        '"><div class="layer-row"><button class="layer-main" data-action="expand" data-id="' +
        layer.id +
        '" aria-expanded="' +
        isOpen +
        '" aria-label="Inspect ' +
        layer.name +
        '"><span class="layer-preview"><img alt="" src="' + specimen.swatches +
        layer.id +
        '.png"></span><span><span class="layer-name">' +
        layer.name +
        '</span><span class="layer-sub">' +
        entries.length +
        " parts</span></span>" +
        icon("right") +
        "</button>" +
        toggleButton("layer", layer.id, l.visible, layer.name) +
        "</div>" +
        detail +
        "</div>"
      );
    })
    .join("");
}
function render() {
  renderLayers();
  $("cut-options").hidden = state.mode !== "cutaway";
  $("whole").setAttribute("aria-pressed", state.mode === "whole");
  $("cutaway").setAttribute("aria-pressed", state.mode === "cutaway");
  $("labels").disabled = !ready || state.mode === "cutaway";
  $("labels").setAttribute("aria-pressed", state.labels && state.mode === "whole");
  $("labels").title = state.mode === "cutaway" ? "Labels are off in cutaway." : "";
  $("cut-position").value = state.position;
  $("cut-width").value = state.width;
  $("reveal").value = state.reveal;
  $("position-value").textContent = state.position + "%";
  $("width-value").textContent = state.width + "%";
  $("focus-badge").hidden = !state.isolated;
  $("focus-badge").firstElementChild.textContent = state.isolated
    ? "Isolated · " + labels[state.isolated]
    : "";
  syncViewer();
}
function syncViewer() {
  if (ready) viewer.update(state);
  wordLabels.update(
    playing && ready && !changing && state.labels && state.mode === "whole",
  );
}

// ---------- Next layer ----------

const TRANSITION_SECONDS = 5; // how long the picture-to-picture transition lasts
const TRANSITION_TILE_ROWS = 56; // how many rows of orbs the picture breaks into
const nextLayer = $("next-layer");
const finale = $("finale");
let changing = false, // the words are clearing or the picture is changing
  change = 0; // bumps to call off a change that is under way

// Whether a layer would still be in view with the outermost one put away.
function hasDeeperLayer() {
  const top = layerOrder.indexOf(viewer.topLayer);
  return layerOrder
    .slice(top + 1)
    .some((id) => state.layers[id].visible && state.layers[id].opacity > 0.001);
}
function updateAdvance() {
  const open = !changing && !state.isolated && wordLabels.canAdvance;
  nextLayer.hidden = !open || !hasDeeperLayer();
  finale.hidden = !open || hasDeeperLayer();
}
const frames = (count) =>
  new Promise((resolve) => {
    const step = () => (count-- > 0 ? requestAnimationFrame(step) : resolve());
    step();
  });

// The words blur away, then the snake breaks into little orbs that settle as the next
// layer down. `again` starts over from the outside instead.
async function advance(again) {
  if (changing || state.isolated || !wordLabels.canAdvance) return;
  const id = ++change;
  changing = true;
  updateAdvance();
  audio.unlock();
  await wordLabels.clear();
  if (id !== change) return;

  const before = state;
  const after = again ? newState() : structuredClone(state);
  if (again) after.labels = before.labels;
  else after.layers[viewer.topLayer].visible = false;
  const canvas = viewer.renderer.domElement;
  let done;
  if (fx.ready) {
    // Both pictures are taken from the same spot, so the camera holds still until the end.
    viewer.frozen = true;
    const to = fx.snapshot(viewer.capture(after));
    const from = fx.snapshot(viewer.capture(before));
    done = fx.transition(from, to, TRANSITION_SECONDS, TRANSITION_TILE_ROWS);
    audio.transition(TRANSITION_SECONDS);
    // The orbs start as an exact copy, so the live view can slip out from under them.
    await frames(2);
    if (id !== change) return;
    canvas.style.visibility = "hidden";
  }
  if (again) {
    wordLabels.reset();
    selected = expanded = null;
    showNote(0);
  }
  state = after;
  render();
  await done;
  if (id !== change) return;
  endChange();
}
function endChange() {
  change++;
  if (!changing) return;
  changing = false;
  viewer.frozen = false;
  if (ready) viewer.renderer.domElement.style.visibility = "";
  fx.finish();
  wordLabels.unclear();
  render();
}
nextLayer.onclick = () => advance(false);
$("play-again").onclick = () => advance(true);
$("pick-animal").onclick = () => {
  location.hash = "";
};
function leaveFocus() {
  if (state.isolated) {
    state.isolated = null;
    if (ready) viewer.unfocus();
  }
}
function isolate(id) {
  if (!ready) return;
  if (id === null || state.isolated === id) {
    leaveFocus();
  } else {
    state.isolated = id;
    viewer.focus(id);
    showNote(catalog.findIndex((l) => l.id === owner[id]));
  }
  render();
}
function setMode(mode) {
  leaveFocus();
  state.mode = mode;
  render();
}
function setViewAction(mode) {
  for (const id of ["pan", "orbit"]) {
    $(id).classList.toggle("active", id === mode);
    $(id).setAttribute("aria-pressed", id === mode);
  }
  if (ready) viewer.action(mode);
}
$("layer-list").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-action]");
  if (!btn) return;
  const id = btn.dataset.id,
    action = btn.dataset.action;
  switch (action) {
    case "expand":
      expanded = expanded === id ? null : id;
      selected = null;
      if (expanded) showNote(catalog.findIndex((l) => l.id === id));
      break;
    case "select":
      selected = selected === id ? null : id;
      break;
    case "layer":
      leaveFocus();
      state.layers[id].visible = !state.layers[id].visible;
      break;
    case "part":
      leaveFocus();
      state.parts[id].visible = !state.parts[id].visible;
      break;
    case "isolate":
      isolate(id);
      return;
  }
  render();
  // Replacing a row should retain keyboard focus on the same control.
  $("layer-list")
    .querySelector('[data-action="' + action + '"][data-id="' + id + '"]')
    ?.focus({ preventScroll: true });
});
$("layer-list").addEventListener("input", (e) => {
  const range = e.target;
  if (!range.dataset.range) return;
  leaveFocus();
  state[range.dataset.range][range.dataset.id].opacity =
    Number(range.value) / 100;
  range.previousElementSibling.textContent = range.value + "%";
  $("focus-badge").hidden = true;
  syncViewer();
});
$("frame-opening").onclick = () => {
  if (ready) viewer.frameOpening(state.position, state.width);
};
$("whole").onclick = () => setMode("whole");
$("cutaway").onclick = () => setMode("cutaway");
$("cut-position").oninput = (e) => {
  leaveFocus();
  state.position = Number(e.target.value);
  render();
};
$("cut-width").oninput = (e) => {
  leaveFocus();
  state.width = Number(e.target.value);
  render();
};
$("reveal").onchange = (e) => {
  leaveFocus();
  state.reveal = e.target.value;
  render();
};
$("labels").onclick = () => {
  state.labels = !state.labels;
  render();
};
$("game-sounds").onclick = () => {
  audio.enabled = !audio.enabled;
  $("game-sounds").setAttribute("aria-pressed", audio.enabled);
  if (audio.enabled) audio.unlock();
  else audio.stopCues();
};
const musicPlay = $("music-play");
const soundtrack = $("soundtrack");
function updateMusicButton() {
  const playing = !audio.music.paused;
  musicPlay.textContent = playing ? "Pause" : "Play";
  musicPlay.setAttribute("aria-label", playing ? "Pause music" : "Play music");
}
function playMusic() {
  $("music-status").textContent = "";
  const playing = audio.playMusic(soundtrack.value);
  updateMusicButton();
  playing.catch((error) => {
    if (error.name === "AbortError") return;
    $("music-status").textContent = "Could not play music. Try again.";
    updateMusicButton();
  });
}
audio.music.addEventListener("play", updateMusicButton);
audio.music.addEventListener("pause", updateMusicButton);
musicPlay.onclick = () => {
  if (audio.music.paused) {
    playMusic();
  } else {
    audio.music.pause();
    updateMusicButton();
  }
};
soundtrack.onchange = () => {
  if (!audio.music.paused) playMusic();
};
$("focus-badge").querySelector("button").onclick = () => isolate(null);
$("orbit").onclick = () => setViewAction("orbit");
$("pan").onclick = () => setViewAction("pan");
$("fit").onclick = () => {
  if (ready) {
    leaveFocus();
    viewer.fit();
    render();
  }
};
$("zoom-in").onclick = () => {
  if (ready) viewer.zoomBy(1.28);
};
$("zoom-out").onclick = () => {
  if (ready) viewer.zoomBy(1 / 1.28);
};
function reset() {
  endChange();
  leaveFocus();
  wordLabels.reset();
  const showLabels = state.labels;
  state = newState();
  state.labels = showLabels;
  selected = expanded = null;
  render();
  showNote(0);
}
$("reset").onclick = reset;
$("prev-note").onclick = () => showNote(note - 1);
$("next-note").onclick = () => showNote(note + 1);
const hud = $("layer-hud");
const goHome = $("go-home");
const openExplorer = $("open-explorer");
goHome.onclick = () => {
  location.hash = "";
};
openExplorer.onclick = () => {
  history.replaceState(history.state, "", lesson.settingsHref);
  showScreen();
};
function closeExplorer() {
  history.replaceState(history.state, "", lesson.href);
  showScreen();
}
$("close-explorer").onclick = closeExplorer;

const fullscreen = $("fullscreen");
fullscreen.hidden = !document.fullscreenEnabled;
fullscreen.onclick = async () => {
  if (document.fullscreenElement) await document.exitFullscreen();
  else await document.documentElement.requestFullscreen();
};
document.addEventListener("fullscreenchange", () => {
  const active = Boolean(document.fullscreenElement);
  fullscreen.setAttribute("aria-pressed", active);
  fullscreen.querySelector("span").textContent = active
    ? "Exit full screen"
    : "Full screen";
});
const dialog = $("dialog");
document.addEventListener("keydown", (event) => {
  if (
    event.key === "Escape" &&
    !event.defaultPrevented &&
    hud.open &&
    !dialog.open
  ) {
    event.preventDefault();
    closeExplorer();
  }
});
function openDialog(kicker, html) {
  $("dialog-kicker").textContent = kicker;
  $("dialog-body").innerHTML = html;
  dialog.setAttribute("aria-label", kicker);
  dialog.showModal();
}
$("dialog-close").onclick = () => dialog.close();
dialog.addEventListener("click", (e) => {
  if (e.target === dialog) {
    const r = dialog.getBoundingClientRect();
    if (
      e.clientX < r.left ||
      e.clientX > r.right ||
      e.clientY < r.top ||
      e.clientY > r.bottom
    )
      dialog.close();
  }
});
$("guide").onclick = () =>
  openDialog(
    "Field guide",
    (specimen.guide ?? '<h2>Blue racer</h2><em>Coluber constrictor foxii</em><p>Look for the dark mask around the eyes, the pale chin, and the blue-green flanks. This fast-moving, nonvenomous snake lives in parts of the Great Lakes region.</p><dl><div><dt>Family</dt><dd>Colubridae</dd></div><div><dt>Adult length</dt><dd>Up to about 1.5 metres</dd></div><div><dt>Habitats</dt><dd>Prairies, savannas, and open woods</dd></div></dl><p>This illustrated specimen uses simplified anatomy. Colors distinguish structures that can be difficult to see inside a living animal.</p><a href="https://www.ontario.ca/page/blue-racer-recovery-strategy" target="_blank" rel="noreferrer">Species account · Ontario</a> &nbsp; <a href="https://www.msdvetmanual.com/exotic-and-laboratory-animals/reptiles/overview-of-reptiles" target="_blank" rel="noreferrer">Reptile anatomy · MSD</a>') +
      '<p>Music by Kevin MacLeod (Incompetech), re-encoded as MP3. <a href="https://www.incompetech.com/music/royalty-free/index.html?isrc=USUAN1400037">Carefree</a>, <a href="https://incompetech.com/music/royalty-free/index.html?Search=Search&amp;isrc=USUAN1100382">Cherry Blossom</a>, and <a href="https://incompetech.com/music/royalty-free/index.html?Search=Search&amp;isrc=USUAN1300011">Local Forecast – Slower</a> are licensed under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p>' +
      '<p>Game sounds are nature recordings. The water drops, frog, wind, wing flutter, and splash are from <a href="https://bigsoundbank.com/">BigSoundBank</a> (<a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a>). One bluebird call is <a href="https://commons.wikimedia.org/wiki/File:Sialia_currucoides_-_Mountain_Bluebird_XC254429.mp3">Mountain Bluebird XC254429</a> by Jonathon Jongsma (<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>). The other bluebird calls, the bluebird song, and the bear are from the <a href="https://commons.wikimedia.org/wiki/File:Yellowstone_sound_library_-_Mountain_Bluebird_-_001.mp3">Yellowstone sound library</a> by NPS &amp; MSU Acoustic Atlas / Jennifer Jerrett (public domain).</p>',
  );
$("help").onclick = () =>
  openDialog(
    "Viewer help",
    "<h2>Explore the specimen</h2><ul><li>Drag a word to the matching part of the animal. Match every word, then choose <strong>Next</strong> to go one layer deeper.</li><li>Drag the animal to turn it. Pinch or scroll to zoom. Use two fingers, a right drag, or the hand tool to pan.</li><li>Use an eye button to show or hide a system. Open its row to change opacity or inspect individual parts.</li><li>Select a part and choose <strong>Isolate &amp; focus</strong> to see it up close. Close the isolation label to restore your view.</li><li>Choose <strong>Cutaway</strong>, pick a system to reveal, and slide the opening from head to tail. The word game pauses in cutaway.</li></ul>",
  );

// Stable IDs are the same dotted paths carried in glTF extras and Blender properties.
function resolve(id, kind) {
  if (typeof id !== "string") throw TypeError("Expected a specimen ID");
  const key = id.split(".").at(-1);
  if (!Object.hasOwn(state[kind], key))
    throw RangeError("Unknown specimen ID " + id);
  const path =
    kind === "parts" ? `${specimen.rootId}.${owner[key]}.${key}` : `${specimen.rootId}.${key}`;
  if (id.includes(".") && id !== path)
    throw RangeError("Unknown specimen path " + id);
  return key;
}
function setItem(kind, id, changes) {
  const key = resolve(id, kind),
    p = state[kind][key];
  if (
    changes.opacity !== undefined &&
    (!Number.isFinite(changes.opacity) ||
      changes.opacity < 0 ||
      changes.opacity > 1)
  )
    throw RangeError("Opacity must be between 0 and 1");
  leaveFocus();
  if (changes.visible !== undefined) p.visible = Boolean(changes.visible);
  if (changes.opacity !== undefined) p.opacity = changes.opacity;
  render();
}
const atlas = {
  catalog: structuredClone(catalog),
  getState: () => structuredClone(state),
  setLayer: (id, options) => setItem("layers", id, options),
  setPart: (id, options) => setItem("parts", id, options),
  isolate: (id) => isolate(id === null ? null : resolve(id, "parts")),
  reset,
  cutaway(reveal, position = 25, width = 14) {
    if (
      !["organs", "muscles", "nerves", "bones"].includes(reveal) ||
      !Number.isFinite(position) ||
      !Number.isFinite(width) ||
      position < 0 ||
      position > 100 ||
      width < 3 ||
      width > 55
    )
      throw RangeError("Invalid cutaway system, position, or width");
    leaveFocus();
    Object.assign(state, { mode: "cutaway", reveal, position, width });
    render();
  },
  whole: () => setMode("whole"),
};
window.specimenAtlas = atlas;
window[specimen.rootId + "Atlas"] = atlas;

function loadViewer() {
  $("poster").src = specimen.poster;
  $("loading").textContent = "Loading…";
  return viewer.load().catch((err) => {
    ready = false;
    wordLabels.update(false);
    console.error("Specimen viewer failed", err);
    $("renderer-state").textContent = "Still illustration";
    $("loading").innerHTML =
      '3D view unavailable. <button id="retry">Retry</button>';
    $("retry").onclick = () => location.reload();
    document
      .querySelectorAll(
        ".camera-tools button,.inspector button,.inspector input,.inspector select,#labels",
      )
      .forEach((el) => (el.disabled = true));
    $("poster").hidden = false;
    return false;
  });
}

function showScreen() {
  // A new document releases the previous high-resolution specimen's GPU resources.
  const requested = routeLesson();
  if (requested && requested.id !== lesson.id) {
    location.reload();
    return;
  }
  const wasPlaying = playing;
  const settings = location.hash === lesson.settingsHref;
  playing = settings || location.hash === lesson.href;
  $("home-screen").hidden = playing;
  $("viewport").hidden = !playing;
  openExplorer.setAttribute("aria-expanded", settings);

  if (!playing) {
    if (dialog.open) dialog.close();
    if (hud.open) hud.close();
    endChange();
    wordLabels.update(false);
    audio.music.pause();
    audio.stopCues();
    fx.clear();
    if (wasPlaying) $("home-heading").focus({ preventScroll: true });
    return;
  }

  atlas.ready ??= loadViewer();
  if (ready && !wasPlaying) viewer.resize();
  syncViewer();
  if (settings) {
    if (!hud.open) hud.show();
  } else {
    if (dialog.open) dialog.close();
    const returnFocus = hud.open ? openExplorer : goHome;
    if (hud.open) hud.close();
    returnFocus.focus({ preventScroll: true });
  }
}

render();
window.addEventListener("hashchange", showScreen);
showScreen();
