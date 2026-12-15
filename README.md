# Fieldwork · Picture and anatomy explorer

The home screen offers two kinds of lessons, and each one has its own specimen, layer explorer, and word cards:

- **3D models** that turn in every direction: the blue racer, the [emperor angelfish](modeling/emperor-angelfish/README.md), the [red-eyed tree frog](modeling/frog/README.md), the [hawksbill sea turtle](modeling/field-studies/hawksbill-sea-turtle/README.md), the [cheetah](modeling/cheetah/README.md), and the [octopus, gecko, and ant](modeling/field-studies/README.md). Each layer has separate parts, and a cutaway can open a window into the body.
- **2D picture lessons** include the bottlenose dolphin, grizzly bear, mountain bluebird, and galleon sailing ship. Each layer can offer a painted cutaway or a zoom into a separate illustration. See the [picture authoring guide](pictures/README.md).

Both kinds are drawn with Three.js on WebGPU, through the same camera, zoom, word game, and layer transition.

The blue racer lesson is an interactive anatomical illustration of an adult blue racer (_Coluber constrictor foxii_) for landscape tablets. The editable Blender scene contains the specimen, its packed textures, a transparent-background camera, and the studio lights. The GLB contains the specimen at a modeled body length of 1.35 metres.

## Open the viewer

```sh
npm ci
npm run dev
```

Open the local address printed by Vite and choose **Blue racer** on the home page. For a production build, run `npm run build` and serve `dist/` over HTTPS. Three.js uses WebGPU when available and can fall back to WebGL 2. The status inside Layer explorer identifies the active renderer. Fonts and model assets are served locally.

## Explore

- Use **Home** in the top-left corner to pick a lesson. Open Layer explorer with the **Layers** icon in the top-right corner or **Layers & sound** on the Blue racer card. Close it or press **Escape** to return to the edge-to-edge view.
- Drag to orbit. Pinch or scroll to zoom. Pan with two fingers, a right drag, or the hand tool. On a picture lesson, a drag pans instead.
- Toggle an eye to show or hide a layer. On a 3D lesson, expand a row to adjust layer opacity or select an individual part.
- Select **Isolate & focus** to inspect a part. Close the isolation label to return to the previous camera and visibility settings.
- Choose **Cutaway**, select a system, and adjust the opening’s position and width. **Frame opening** zooms to that section.
- To study the heart in place, choose an organ cutaway around 23% of body length. Reduce **Right lung** opacity inside the Organs row and restore it as desired.

## Read and match

Drag the top word card to the matching part of the snake. A match pins the word to the snake and brings the next card forward. A missed card goes back to the stack. Turn the snake or zoom in for small parts and the belly.

Match every word on a layer and a **Next** button appears in the lower left. It clears the words, breaks the snake into little orbs, and settles them as the next layer down. After the last layer, **Play again** starts over from the skin.

The game uses the outermost visible layer in Layer explorer. Hiding a layer there also reveals the next set of words, without the transition. A 3D cutaway pauses the game. A painted cutaway or close-up has its own word cards. The **Labels** button in Layer explorer turns it on or off, and **Reset anatomy** clears the pins.

Edit `modeling/reading-labels.json` to set whether labels start on, choose the words for each layer, and change the order of the cards. Each card has a `word` and one or more `targets`. Use the layer and part keys from `modeling/anatomy.json` to connect a card to a mesh. An optional `section` range narrows a target by its position from head (0) to tail (1). An optional `material` name narrows it to a named surface in the model. For example, the **Nose** card targets the meshes for the nostrils on `racer.skin.head_shields`.

In Layer explorer, choose any song in **Nature playlist** and press **Play**. The three songs play in order and repeat. The **Single song** choices loop individually. **Game sounds** controls the game cues separately.

The sounds and effects come from the 2D game, Inside the Animals. Picking up a card plays a water drop. A match plays an animal call and a sparkling burst, the word floats to its spot, and a line draws to the part. A miss on the snake's picture plays a frog and the card shakes its head back in the stack. Matching every word on a layer sets off fireworks, confetti, and a longer animal sound. The wind blows while the layers change.

`modeling/sounds.json` chooses the clips for each moment, from `public/audio/`. When a moment lists several clips, one is picked each time. A specimen can replace any moment with its own `sounds`. The bear splashes and growls, and the bluebird chirps and sings. The effects are drawn by `src/game/fx.js` on a WebGPU canvas over the specimen. Without WebGPU the game plays without them, and **Next** changes layers at once. The effects play even when the device asks for reduced motion, as they do in the 2D game.

### Audio credits

The tracks are by Kevin MacLeod (Incompetech), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and re-encoded as MP3.

- [Carefree](https://www.incompetech.com/music/royalty-free/index.html?isrc=USUAN1400037)
- [Cherry Blossom](https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN1100382)
- [Local Forecast – Slower](https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN1300011)
- [Island Meet and Greet](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN2000004)
- [Monkeys Spinning Monkeys](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1400011)
- [Beachfront Celebration](https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1200022)

The three playlist mixes are level-matched and include short field recordings at their openings and endings. *Island Meet and Greet* and *Beachfront Celebration* include [Sailboat Bow by myLoop](https://freesound.org/people/myLoop/sounds/852108/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). *Monkeys Spinning Monkeys* includes the public-domain Yellowstone mountain bluebird recording credited below.

The game sounds are nature recordings, trimmed, filtered, and level-matched.

| Clip | Moment | Source | License |
| --- | --- | --- | --- |
| `drop-1.mp3`, `drop-2.mp3` | picking up a word | _Drops of water #1_, [BigSoundBank](https://bigsoundbank.com/drops-of-water-1-s1384.html) | CC0 |
| `frog.mp3` | wrong part | _One frog_, [BigSoundBank](https://bigsoundbank.com/one-frog-s0819.html) | CC0 |
| `wind.mp3` | changing layers | _Wind in a tree_, [BigSoundBank](https://bigsoundbank.com/wind-in-a-tree-s0659.html) | CC0 |
| `bluebird/chirp-1.mp3` | right part | Jonathon Jongsma, _Sialia currucoides – Mountain Bluebird XC254429_, via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Sialia_currucoides_-_Mountain_Bluebird_XC254429.mp3) / xeno-canto | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `bluebird/chirp-2.mp3`, `chirp-3.mp3`, `song.mp3` | right part, layer finished | NPS & MSU Acoustic Atlas / Jennifer Jerrett, _Yellowstone sound library – Mountain Bluebird – 001_, via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Yellowstone_sound_library_-_Mountain_Bluebird_-_001.mp3) | Public domain |
| `bluebird/flutter.mp3` | word floating to its spot | _Flight of a pigeon_, [BigSoundBank](https://bigsoundbank.com/flight-of-a-pigeon-s0840.html) | CC0 |
| `bear/splash.mp3` | right part | _Splash big #2_, [BigSoundBank](https://bigsoundbank.com/splash-big-2-s1520.html) | CC0 |
| `bear/growl.mp3` | layer finished | NPS & MSU Acoustic Atlas / Jennifer Jerrett, _Yellowstone sound library – Grizzly Bears Roar – 001_, via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Yellowstone_sound_library_-_Grizzly_Bears_Roar_-_001.mp3) | Public domain |

`voiceover.mp3` came over with the rest and is not played yet.

## Code layout

One page plays one lesson. `src/main.js` fills the home screen and starts the lesson that the address names.

| Folder | What it holds |
| --- | --- |
| `src/specimens/` | One profile per lesson, named after its ID in `modeling/lessons.json`. A profile with `kind: "picture"` is a 2D lesson, and any other profile is a 3D model. |
| `src/specimen.js` | Turns a profile into the specimen the lesson uses, with the same fields for both kinds: layers from the outside in, word cards, field notes, and the stage class that draws it. |
| `src/stage/` | `Stage` owns the WebGPU renderer, the orthographic camera, and the orbit, pan, and zoom controls. `ModelStage` loads a glTF model with cutaways and part picking. `PictureStage` draws each layer picture as a plane and matches words to zones. Each stage lists the extra tools it supports as `features`. |
| `src/lesson/` | `Lesson` owns the anatomy state and keeps the stage, word game, and explorer in step. `LayerAdvance` runs **Next** and **Play again**, and `atlas.js` is the scripting interface below. |
| `src/hud/` | The layer explorer, field notes, dialogs, and sound and screen options. The explorer shows only the tools the stage supports. |
| `src/game/` | The word game, sounds, and WebGPU effects. Neither kind of specimen needs its own copy. |

## Lesson catalog

The **Emperor angelfish** lesson opens at `/#emperor-angelfish`. Its [specimen guide](modeling/emperor-angelfish/README.md) covers the gill-and-heart cutaway, part IDs, source assets, and regeneration.

`modeling/lessons.json` lists the home cards. Each entry supplies a name, a short kind such as Snake, an image, and a link to its lesson. Add an optional `settingsHref` when the lesson has its own settings view. The Blue racer opens at `/#blue-racer`, and the layer and sound controls open at `/#blue-racer/layers`.

## Control the anatomy in code

The atlas works for every lesson. `atlas.kind` is `"model"` or `"picture"`, and `atlas.layers` lists the layers from the outside in. Picture lessons support `setLayer`, `reset`, and `whole`. Lessons with authored views also expose `pictureViews` and `setPictureView(id)`. On `/#galleon`, use `await atlas.setPictureView("cargo-hold")` or `await atlas.setPictureView("great-cabin")` after `await atlas.ready`. Pass `null` to return to the base layer.

On a 3D lesson, the same hierarchy is available in Blender object properties, glTF node extras, and the viewer. For example, the heart is `racer.organs.heart`. The catalog of 30 selectable parts is in `modeling/anatomy.json`. Material-specific child meshes carry their enclosing `partId`. The vertex attribute `_SECTION` stores longitudinal position and local height for the movable cutaway.

```js
const atlas = window.racerAtlas;
await atlas.ready;
atlas.cutaway("organs", 23, 14); // Position and width are percentages of body length.
atlas.setPart("racer.organs.right_lung", { opacity: 0.2 });
atlas.isolate("racer.organs.heart");
atlas.isolate(null); // Restore the preceding camera, cutaway, and opacity.
atlas.setPart("racer.organs.right_lung", { opacity: 1 });
atlas.whole();
atlas.setLayer("racer.skin", { visible: false });
```

## Source assets

- `modeling/Blue Racer.blend` — editable master with all materials packed.
- `public/models/blue-racer.glb` — reusable layered specimen with embedded PBR textures.
- `public/models/blue-racer.png` — transparent specimen plate.
- `modeling/build_racer.py`, `modeling/textures.py`, and `modeling/render_details.py` — deterministic model construction, texture baking, and HUD detail renders.

The assets were authored with Blender MCP and Blender 5.2.3. To regenerate from the project root, use Python with Pillow and NumPy for the maps, then a fresh Blender background process.

```sh
python3 modeling/textures.py
blender --background --factory-startup --python modeling/build_racer.py
blender --background "modeling/Blue Racer.blend" --python modeling/render_details.py
blender --background "modeling/Blue Racer.blend" --python-expr "import bpy; bpy.ops.render.render(write_still=True)"
```

## Anatomy references

The pose, colors, organ boundaries, vessel paths, and repeated structures are educational interpretations. Fine surface textures emphasize features that would otherwise be difficult to distinguish.

- Species appearance and habitat. [Ontario blue racer recovery strategy](https://www.ontario.ca/page/blue-racer-recovery-strategy)
- Colubrid lung anatomy and the reptile heart. [MSD Veterinary Manual](https://www.msdvetmanual.com/exotic-and-laboratory-animals/reptiles/overview-of-reptiles)
