# Picture lessons

The bottlenose dolphin, grizzly bear, and mountain bluebird are drawn as stacked 2D pictures instead of 3D models. Each layer is one painted picture of the whole animal, in the same pose. Three.js draws every picture as a flat plane on the WebGPU stage, so the lesson pans, zooms, plays the word game, and breaks into orbs between layers the way a 3D lesson does. A layer can also have its own painted cutaways and close-ups. The galleon uses a single base layer with both kinds of view.

The pictures came from the Inside the Animals game. `bottlenose-dolphin/PROMPTS.md` has the prompts that made the dolphin.

## Files

Each lesson has a folder here and a folder of pictures under `public/pictures/`, both named after the lesson ID in `modeling/lessons.json`:

```
pictures/grizzly-bear/animal.json         the layers and their words
public/pictures/grizzly-bear/skin.png     one picture per layer, named after the layer ID
public/pictures/grizzly-bear/muscles.png
public/pictures/grizzly-bear/organs.png
public/pictures/grizzly-bear/bones.png
public/pictures/grizzly-bear/previews/    small copies for the layer explorer
public/pictures/grizzly-bear/card.webp    the home screen card
src/specimens/grizzly-bear.js             field notes and the field guide
```

Every picture of one animal must be the same size and pose. A transparent or black background works on the black stage. Our pictures are 1536 × 1024.

## animal.json

```json
{
  "id": "bear",
  "directory": "/pictures/grizzly-bear",
  "size": [1536, 1024],
  "sounds": { "correct": ["bear/splash.mp3"], "celebrate": ["bear/growl.mp3"] },
  "layers": [
    {
      "id": "skin",
      "name": "Outside",
      "color": "#62897b",
      "words": [
        { "word": "Ear", "zones": [{ "x": 415, "y": 48, "r": 45 }], "label": { "x": 255, "y": 45 } }
      ]
    }
  ]
}
```

- `id` starts the lesson's stable IDs, such as `bear.skin`. The atlas is `window.bearAtlas`.
- `size` is the size of the pictures in pixels. Every zone and label is measured in these pixels from the top-left corner.
- `sounds` replaces moments in `modeling/sounds.json`. Paths are relative to `public/audio/`. An empty list makes a moment silent.
- `layers` run from the outside in, the order the game peels them away. The `id` names the picture.

Each word has:

- `word`, the text on the card.
- `zones`, where a drop counts. A zone is a circle `{x, y, r}` or an ellipse `{x, y, rx, ry, angle}`, with `angle` in degrees, clockwise. Give several zones when the part appears more than once, such as four paws.
- `label`, where the word settles once it is matched. When that spot is off screen or taken, the word finds a free spot near its part.
- `points`, optional, where the word's lines end. Without it, a line goes to the middle of each zone.

Zones are 15% bigger than written, and a drop within 70 screen pixels of the right zone counts, unless it lands clearly on another word's part. A bigger part around the right one, such as the head around the eye, doesn't count against it. Both numbers are at the top of `src/stage/picture-stage.js`.

## Place the words

Open a lesson with `?debug` before the `#`, for example `http://localhost:5173/?debug#grizzly-bear`. Every zone of the layer in view is outlined in yellow, and a click on the picture logs its pixel coordinates in the browser console.

## Add a picture lesson

1. Put the pictures in `public/pictures/<lesson-id>/`.
2. Make the previews and the card. On macOS:

   ```sh
   cd public/pictures/<lesson-id>
   mkdir -p previews
   for layer in skin muscles organs bones; do sips -Z 384 $layer.png --out previews/$layer.png; done
   cwebp -q 82 -alpha_q 90 -resize 0 420 skin.png -o card.webp
   ```

   Crop the card to the animal with `cwebp -crop x y width height`. The dolphin's card has its black background keyed out first, so it sits on the card's green.

3. Write `pictures/<lesson-id>/animal.json`.
4. Write `src/specimens/<lesson-id>.js`, with one field note per layer:

   ```js
   import animal from "../../pictures/<lesson-id>/animal.json";

   export default {
     kind: "picture",
     ...animal,
     notes: ["One note for each layer, from the outside in."],
     guide: "<h2>Name</h2><em>Species</em><p>…</p>",
   };
   ```

5. Add the lesson to `modeling/lessons.json`.

## Cutaways and close-ups

A picture layer can declare a `views` array. The [galleon profile](../src/specimens/galleon.js) includes both kinds. A lesson may have one base layer or several peelable layers. Only the outermost visible layer offers its views.

| Field | Cutaway | Zoom |
| --- | --- | --- |
| `kind` | `"cutaway"` | `"zoom"` |
| `image` | A transparent patch sized to the opening | A full illustration at the specimen's `size` |
| Placement | `rect: [left, top, width, height]` in base picture pixels | `focus: {x, y, width, height}` centers the highlighted entrance on the base picture. Width and height are optional. |
| Word coordinates | In the whole picture, including the patch's offset | In the close-up picture |

Give each view an `id`, a short `name`, a field `note`, and its own `words`. Layer and view IDs must be unique within the specimen. Image paths are relative to the profile's `directory`. A layer can override its default PNG and thumbnail paths using `image` and `preview`.

Cutaways trace the opening and slide the surface back. Set `material: "wood"` on a cutaway for wood shavings along the cut. A zoom highlights and names its entrance before moving through it. Profiles can override the four transition cues with `cutawayOpen`, `cutawayClose`, `zoomIn`, and `zoomOut` in `sounds`.

Choosing an open cutaway again closes it. Zoom out returns to the previous overview or cutaway and restores its camera. Matching words in one view preserves progress in the others. Finishing every word on the layer and its views unlocks the next layer or the finale.

The [ship art prompts](galleon/PROMPTS.md) describe the illustrations behind the lesson.
