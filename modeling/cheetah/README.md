# Cheetah

Open **Cheetah** on the animal picker, or go directly to `/#cheetah/layers`. This adult *Acinonyx jubatus* is posed in the extended suspension phase of a gallop. Its four legs occupy different positions. Orbit underneath to see the pads, semi-retractile claws and foreleg dewclaws.

## Find the heart

1. Choose **Cutaway** and **Organs**. Set the position to **27%** and the width to **19%**, then choose **Frame opening**.
2. Expand **Organs**, choose **Left lung**, and lower its opacity to **15%**. The pointed apex of the heart sits toward the belly. Follow a coronary vessel up to the larger vessels at its base.
3. Choose **Heart** and **Isolate & focus** to turn it over. Closing isolation restores the cutaway. Set the left lung back to **100%** to cover the heart again.

The five layers contain **86 selectable parts**. The snake and cheetah share the viewer, teaching controls and word-matching game. Tree nodes carry stable `id` values and each renderable mesh carries its fully qualified `partId`. The three components of the per-vertex `_SECTION` attribute describe longitudinal position, flank depth and distance below the trunk. An organ window leaves the far flank and the distal legs in place.

```js
const cheetah = window.cheetahAtlas;
await cheetah.ready;
cheetah.cutaway("organs", 27, 19);
cheetah.setPart("cheetah.organs.left_lung", { opacity: 0.15 });
cheetah.isolate("cheetah.organs.heart");
cheetah.isolate(null);
cheetah.setPart("cheetah.organs.left_lung", { opacity: 1 });
cheetah.whole();
cheetah.setLayer("cheetah.skin", { visible: false });
```

## Assets and regeneration

[Cheetah.blend](Cheetah.blend) contains the artwork, packed pigment and relief maps, an orthographic body camera, three 135 mm portrait cameras, and four studio lights. The [GLB and transparent illustrations](../../public/models/cheetah/) are ready for the viewer. The GLB is exported in metres. [anatomy.json](anatomy.json) defines selectable structures and [reading-labels.json](reading-labels.json) defines the word cards.

The [four rendered views](Cheetah%20views.jpg) show the frontal, three-quarter and profile studies above the gallop. The frontal study places the eye centers roughly 44% of the cheek width apart. The profile extends to the shoulder to show the slope of the nape and the throat above the reaching forelegs. The [transparent running plate](../../public/models/cheetah/plate.png) renders at 3840 × 2160.

The coat uses 4K color and tangent-space normal maps. Guard hairs follow the surface flow and pick up pigment at their roots. The lung surfaces have their own fine lobular texture. The near and far lungs, heart, bronchi, great vessels, diaphragm and abdominal organs each have separate controls. Colors, small branches and the grouping of paired structures are educational interpretations of felid anatomy.

Run these commands from the repository root with Blender 5.2 and a Python environment containing NumPy and Pillow. Intermediate meshes and texture maps go into the ignored `modeling/maps/cheetah/` directory.

```sh
blender -b --factory-startup --python-exit-code 1 --python modeling/cheetah/prepare.py
python3 modeling/cheetah/coat.py
python3 modeling/cheetah/tissue.py
blender -b --factory-startup --python-exit-code 1 --python modeling/cheetah/build.py
blender -b modeling/cheetah/Cheetah.blend --python-exit-code 1 --python modeling/cheetah/render.py
python3 modeling/cheetah/card.py
```

## Photographic texture credits

The face crops and shoulder spot samples in `pigment/` are adapted photographs. They were cropped, colour adjusted, projected onto the sculpt and blended into the coat. The eye highlights were reduced and the lips closed for the running pose. These credits also travel with the Blender and GLB files.

- Andy Morffew, *Female Cheetah*, Zimanga, 2023. Frontal facial fur, pinnae, eye and nose detail, and shoulder spot samples. [Photograph](https://commons.wikimedia.org/wiki/File:Female_Cheetah_%2852655913086%29.jpg) · [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/)
- Bilby, *Cheetah portrait side*, Monarto Zoological Park, 2010. Lateral cheek and neck fur. [Photograph](https://commons.wikimedia.org/wiki/File:Cheetah_portrait_side.jpg) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

## Anatomy references

- Monarto head study in three-quarter view. [Bilby, *Cheetah portrait front*](https://commons.wikimedia.org/wiki/File:Cheetah_portrait_front.jpg)

- The lowered head, left foreleg reach and tail carriage follow the [Cheetah Conservation Fund running photograph](https://cheetah.org/wp-content/uploads/2019/05/Learn_AboutCheetahs_9_1000-600.jpg). The [species guide](https://cheetah.org/learn/about-cheetahs/) describes the animal and its coat.
- Shoulder, hip and limb musculature. [Hudson et al., cheetah forelimb](https://doi.org/10.1111/j.1469-7580.2011.01344.x) and [hindlimb](https://pmc.ncbi.nlm.nih.gov/articles/PMC3077520/)
- Comparative lung lobes, mediastinum and cardiac relationships. [University of Minnesota carnivore thorax lab](https://vanat.ahc.umn.edu/carnLabs/Lab11/Lab11.html)
