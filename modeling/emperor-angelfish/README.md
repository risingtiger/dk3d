# Emperor angelfish

An adult *Pomacanthus imperator*, modeled at approximately 32 cm from lip to tail. Choose **Emperor angelfish** on the Fieldwork home screen, or open `/#emperor-angelfish/layers` to start in Layer explorer.

To find the heart in place, choose **Cutaway → Organs**. Move the opening to **22%** and set its width to **23%**. Expand **Organs**, select **Left gills**, and lower their opacity. The heart sits low, between and just behind the gills. Select **Heart → Isolate & focus** for a closer look. Closing isolation restores the previous dissection.

The five layers contain 48 selectable structures. Bilateral features share an ID where students study them as a pair. The left and right gills have separate IDs. The model uses an adult emperor angelfish exterior and an illustrative teleost interior. Fine branches, tissue colors, and the sizes of small features are simplified for teaching.

## In code

```js
const fish = window.imperatorAtlas;
await fish.ready;
fish.cutaway("organs", 22, 23);
fish.setPart("imperator.organs.left_gills", { opacity: 0.16 });
fish.isolate("imperator.organs.heart");
fish.isolate(null);
fish.setPart("imperator.organs.left_gills", { opacity: 1 });
fish.whole();
fish.setLayer("imperator.skin", { visible: false });
```

The active lesson is also exposed as `window.specimenAtlas`. The Blender collections, glTF node extras, part controls, and word cards use the IDs in `anatomy.json`. On each mesh, `_SECTION.x` runs from head to tail and `_SECTION.y` runs across the flank for the movable opening.

## Source assets

- **Emperor Angelfish.blend** contains the layered specimen, packed pigment and tangent-space scale maps, camera, and four studio lights. The GLB contains the specimen at physical scale.
- **build.py** constructs the model, including the scale panels, soft fin membranes, branched rays, segmented muscles, filament combs, and vertebral arches.
- **paint.py** generates the bilateral 4K scale relief and pigment maps. The stripes, mask, and scale relief continue over the raised gill covers and dorsal fin.
- **render.py** renders the landscape plate, card, and five HUD previews to `public/models/emperor-angelfish/`.

To rebuild with Blender 5.2 and Python with NumPy and Pillow installed, run these commands from the repository root.

```sh
python3 modeling/emperor-angelfish/paint.py modeling/maps/emperor-angelfish
blender --background --factory-startup --python-exit-code 1 --python modeling/emperor-angelfish/build.py
blender --background "modeling/emperor-angelfish/Emperor Angelfish.blend" --python-exit-code 1 --python modeling/emperor-angelfish/render.py
```

## References

- Adult coloration, juvenile transformation, habitat, maximum size, and the preopercular spine. [Australian Museum species account](https://australian.museum/learn/animals/fishes/emperor-angelfish-pomacanthus-imperator/)
- Fin structure, body form, scale ridges, lateral line, and dentition. [Smithsonian Tropical Research Institute species account](https://biogeodb.stri.si.edu/caribbean/en/thefishes/species/5653)
- Internal organ arrangement, gill filaments, and lateral-line sensing. [Western Australian Fisheries, Marine Waters anatomical plate](https://marinewaters.fish.wa.gov.au/mwwp/wp-content/uploads/2019/02/2842-17-Bony-Fish-internal-anatomy-labelling-w-info-MAY19.pdf)
