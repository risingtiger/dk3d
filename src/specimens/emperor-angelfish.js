import catalog from "../../modeling/emperor-angelfish/anatomy.json";
import readingLabels from "../../modeling/emperor-angelfish/reading-labels.json";
import fish from "../../modeling/emperor-angelfish/specimen.json";

export default {
  id: fish.rootId,
  catalog,
  readingLabels,
  model: fish.model,
  poster: fish.poster,
  previews: fish.swatches.replace(/\/$/, ""),
  sectionParts: fish.openingParts,
  sectionLabel: "Head to tail",
  target: fish.cameraTarget,
  viewOffset: fish.cameraOffset,
  frameWidth: fish.frameWidth,
  frameHeight: fish.frameHeight,
  cutPosition: 25,
  notes: fish.notes,
  guide: fish.guide,
};
