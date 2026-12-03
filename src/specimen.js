import { ModelStage } from "./stage/model-stage.js";
import { PictureStage } from "./stage/picture-stage.js";

/** Public files are served from the app's base URL, which may be a subfolder. */
export const assetUrl = (path) => import.meta.env.BASE_URL + path.replace(/^\//, "");

// The order a 3D specimen's layers peel away, from the outside in.
const modelLayerOrder = ["skin", "muscles", "bones", "nerves", "organs"];

const stages = { model: ModelStage, picture: PictureStage };

/**
 * Turn a lesson and its profile from `src/specimens/` into the specimen the lesson uses, whatever
 * kind of art it has. Every specimen has:
 * - `id`, the first part of its stable dotted IDs, such as "racer" in "racer.skin.eyes"
 * - `kind`, "model" for a layered glTF model or "picture" for stacked 2D pictures
 * - `Stage`, the class that draws it
 * - `name` and `noun`, such as "Blue racer" and "snake"
 * - `layers` from the outside in, each with `id`, `name`, `color`, `preview`, `note`, and `parts`
 *   (an empty object when the specimen has no separate parts)
 * - `words` (cards by layer ID) and `labelsEnabled` for the word game
 * - `poster`, `guide`, `cutPosition`, and `sounds` (moments that replace the shared clips)
 * plus whatever its kind of stage reads.
 */
export function loadSpecimen(lesson, profile) {
  const common = {
    name: lesson.name,
    noun: lesson.kind.toLowerCase(),
    guide: profile.guide,
    cutPosition: profile.cutPosition ?? 25,
  };
  const specimen =
    profile.kind === "picture" ? pictureSpecimen(profile, common) : modelSpecimen(profile, common);
  if (specimen.layers.some((layer) => !layer.note))
    console.warn(`${lesson.id} needs one field note per layer`);
  return specimen;
}

function modelSpecimen(profile, common) {
  // The rest of the profile (camera framing, cutaway parts, …) is for the model stage.
  const { catalog, readingLabels, notes, previews, model, poster, sounds = {}, ...stageFields } = profile;
  // Field notes are written in catalog order.
  const layers = (profile.layerOrder ?? modelLayerOrder).flatMap((id) => {
    const index = catalog.findIndex((layer) => layer.id === id);
    if (index < 0) return [];
    const { name, color, parts } = catalog[index];
    return [{ id, name, color, parts, note: notes[index], preview: assetUrl(`${previews}/${id}.png`) }];
  });
  return {
    ...stageFields,
    ...common,
    kind: "model",
    Stage: stages.model,
    layers,
    words: readingLabels.layers,
    labelsEnabled: readingLabels.enabled,
    model: assetUrl(model),
    poster: assetUrl(poster),
    sounds,
  };
}

function pictureSpecimen(profile, common) {
  const picture = (file) => assetUrl(`${profile.directory}/${file}`);
  const layers = profile.layers.map(({ id, name, color, image, preview, views = [] }, index) => ({
    id,
    name,
    color,
    parts: {},
    note: profile.notes[index],
    image: picture(image ?? `${id}.png`),
    preview: picture(preview ?? `previews/${id}.png`),
    views: views.map((view) => ({ ...view, image: picture(view.image) })),
  }));
  return {
    ...common,
    id: profile.id,
    kind: "picture",
    Stage: stages.picture,
    size: profile.size,
    layers,
    words: Object.fromEntries(
      profile.layers.flatMap((layer) => [layer, ...(layer.views ?? [])].map((scope) => [scope.id, scope.words ?? []])),
    ),
    labelsEnabled: profile.labelsEnabled ?? true,
    poster: layers[0].image,
    sounds: {
      ...(layers.some((layer) => layer.views.length) && {
        cutawayOpen: ["views/open.mp3"], cutawayClose: ["views/close.mp3"],
        zoomIn: ["views/enter.mp3"], zoomOut: ["views/return.mp3"],
      }),
      ...profile.sounds,
    },
  };
}
