/**
 * What the learner has chosen to see: each layer's and part's visibility and opacity, the dissection
 * mode and cutaway window, the isolated part, and whether the word game is on.
 */
export function createAnatomyState(specimen) {
  const shown = () => ({ visible: true, opacity: 1 });
  return {
    layers: Object.fromEntries(specimen.layers.map((layer) => [layer.id, shown()])),
    parts: Object.fromEntries(
      specimen.layers.flatMap((layer) => Object.keys(layer.parts).map((part) => [part, shown()])),
    ),
    ...(specimen.kind === "picture" && { pictureView: null }),
    mode: "whole",
    reveal: "organs",
    position: specimen.cutPosition,
    width: 14,
    isolated: null,
    labels: specimen.labelsEnabled,
  };
}

/** Whether a layer deeper than the outermost one would still be in view with that one put away. */
export function hasDeeperLayer(specimen, state, topLayer) {
  const ids = specimen.layers.map((layer) => layer.id);
  return ids
    .slice(ids.indexOf(topLayer) + 1)
    .some((id) => state.layers[id].visible && state.layers[id].opacity > 0.001);
}
