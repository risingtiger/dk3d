import { icon } from "../icons.js";

const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" };
const escape = (text) => String(text).replace(/[&<>"]/g, (c) => entities[c]);

function toggleButton(action, id, visible, label) {
  const name = escape((visible ? "Hide " : "Show ") + label);
  return `<button class="eye" data-action="${action}" data-id="${id}" aria-label="${name}" aria-pressed="${visible}" title="${name}">${icon(visible ? "eye" : "eyeOff")}</button>`;
}

function slider(kind, id, value, label) {
  const percent = Math.round(100 * value);
  return `<label class="range-label">${label}<output>${percent}%</output><input aria-label="${label} for ${id}" type="range" min="0" max="100" value="${percent}" data-range="${kind}" data-id="${id}"></label>`;
}

function partRow(part, label, state, selected) {
  const active = part === selected;
  const details = active
    ? `<div class="part-details">${slider("parts", part, state.parts[part].opacity, "Part opacity")}<button class="focus-btn" data-action="isolate" data-id="${part}">${icon("target")}${state.isolated === part ? "Return to specimen" : "Isolate &amp; focus"}</button></div>`
    : "";
  return `<div class="part-row ${active ? "selected" : ""}"><button class="part" data-action="select" data-id="${part}" aria-expanded="${active}">${escape(label)}</button>${toggleButton("part", part, state.parts[part].visible, label)}</div>${details}`;
}

function layerSummary(layer, specimen, features) {
  if (features.parts) return `${Object.keys(layer.parts).length} parts`;
  return `${specimen.words[layer.id]?.length ?? 0} words`;
}

/**
 * HTML for the layer explorer's rows, from the outside in. A specimen with separate parts gets
 * rows that open to show layer opacity and each part. Otherwise a row only shows or hides its layer.
 */
export function renderLayerList({ specimen, state, features, expanded, selected }) {
  return specimen.layers
    .map((layer) => {
      const { visible, opacity } = state.layers[layer.id];
      const open = features.parts && expanded === layer.id;
      const summary = `<span class="layer-preview"><img alt="" src="${layer.preview}"></span><span><span class="layer-name">${escape(layer.name)}</span><span class="layer-sub">${layerSummary(layer, specimen, features)}</span></span>`;
      const main = features.parts
        ? `<button class="layer-main" data-action="expand" data-id="${layer.id}" aria-expanded="${open}" aria-label="Inspect ${escape(layer.name)}">${summary}${icon("right")}</button>`
        : `<div class="layer-main">${summary}</div>`;
      const detail = open
        ? `<div class="layer-content">${slider("layers", layer.id, opacity, "Layer opacity")}${Object.entries(layer.parts)
            .map(([part, label]) => partRow(part, label, state, selected))
            .join("")}</div>`
        : "";
      return `<div class="layer ${open ? "open" : ""} ${visible ? "" : "hidden-layer"}" style="--color:${layer.color}"><div class="layer-row">${main}${toggleButton("layer", layer.id, visible, layer.name)}</div>${detail}</div>`;
    })
    .join("");
}
