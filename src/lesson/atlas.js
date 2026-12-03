/**
 * A scripting interface to the lesson, at `window.specimenAtlas` and `window.<id>Atlas`. Stable
 * IDs are the dotted paths carried in glTF extras and Blender properties, such as
 * "racer.skin.eyes", or the last part alone.
 */
export function installAtlas(lesson) {
  const { specimen, stage } = lesson;
  const cutawaySystems = specimen.layers.map(layer => layer.id).filter(id => id !== "skin");
  const owner = Object.fromEntries(
    specimen.layers.flatMap((layer) => Object.keys(layer.parts).map((part) => [part, layer.id])),
  );
  const require = (feature, name) => {
    if (!stage.features[feature])
      throw TypeError(`${specimen.name} has no ${name}; it is drawn as ${specimen.kind === "picture" ? "pictures" : "a model"}`);
  };
  const resolve = (id, kind) => {
    if (typeof id !== "string") throw TypeError("Expected a specimen ID");
    const key = id.split(".").at(-1);
    if (!Object.hasOwn(lesson.state[kind], key)) throw RangeError("Unknown specimen ID " + id);
    const path = kind === "parts" ? [specimen.id, owner[key], key] : [specimen.id, key];
    if (id.includes(".") && id !== path.join(".")) throw RangeError("Unknown specimen path " + id);
    return key;
  };
  const setItem = (kind, id, changes) => {
    const key = resolve(id, kind);
    const { opacity, visible } = changes;
    if (opacity !== undefined && !(Number.isFinite(opacity) && opacity >= 0 && opacity <= 1))
      throw RangeError("Opacity must be between 0 and 1");
    lesson.leaveFocus();
    const item = lesson.state[kind][key];
    if (visible !== undefined) item.visible = Boolean(visible);
    if (opacity !== undefined) item.opacity = opacity;
    lesson.render();
  };

  const atlas = {
    kind: specimen.kind,
    layers: structuredClone(
      specimen.layers.map(({ id, name, color, parts }) => ({ id, name, color, parts })),
    ),
    getState: () => structuredClone(lesson.state),
    setLayer: (id, options) => setItem("layers", id, options),
    setPart(id, options) {
      require("parts", "separate parts");
      setItem("parts", id, options);
    },
    isolate(id) {
      require("parts", "separate parts");
      lesson.isolate(id === null ? null : resolve(id, "parts"));
    },
    reset: () => lesson.reset(),
    cutaway(reveal, position = specimen.cutPosition, width = 14) {
      require("cutaway", "cutaway");
      if (
        !cutawaySystems.includes(reveal) ||
        !Number.isFinite(position) ||
        !Number.isFinite(width) ||
        position < 0 ||
        position > 100 ||
        width < 3 ||
        width > 55
      )
        throw RangeError("Invalid cutaway system, position, or width");
      lesson.leaveFocus();
      Object.assign(lesson.state, { mode: "cutaway", reveal, position, width });
      lesson.render();
    },
    ...(specimen.layers.some((layer) => layer.views?.length) && {
      pictureViews: specimen.layers.flatMap((layer) => layer.views.map(({ id, kind, name }) => ({ layer: layer.id, id, kind, name }))),
      setPictureView: (id) => lesson.selectPictureView(id),
    }),
    whole: () => specimen.kind === "picture" ? lesson.selectPictureView(null) : lesson.setMode("whole"),
  };
  window.specimenAtlas = atlas;
  window[specimen.id + "Atlas"] = atlas;
  return atlas;
}
