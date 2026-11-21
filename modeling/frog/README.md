# Red-eyed tree frog

The lesson opens at `/#red-eyed-tree-frog` and the layer explorer at `/#red-eyed-tree-frog/layers`. The posed adult measures 65 mm from snout to rump. Its skin and limb proportions represent *Agalychnis callidryas*. The internal systems illustrate an adult anuran body plan. The visceral shapes and fine vessels are illustrated reconstructions.

## Study the heart

Open **Cutaway**, choose **Organs**, and set the position to **40%** and width to **24%**. In the default pose the left lung is closest to the viewer. Lower its opacity to inspect the heart between the two lungs. Choose **Isolate & focus** on the heart to see the atria, ventricle and outflow tract. Return to the specimen to recover the preceding view.

```js
const atlas = window.frogAtlas;
await atlas.ready;
atlas.cutaway("organs", 40, 24);
atlas.setPart("frog.organs.left_lung", { opacity: 0.15 });
atlas.isolate("frog.organs.heart");
atlas.isolate(null);
atlas.setPart("frog.organs.left_lung", { opacity: 1 });
```

The five systems and their 52 selectable parts have the same IDs in the app catalog, Blender hierarchy, and glTF node extras. The GLB embeds its textures and the vertex attribute `_SECTION` for the movable cutaway. Physical scale is stored on its root. Studio lights and the landscape camera live in the packed Blender master.

## Regenerate from the repository root

Use Blender 5.2, and Python with Pillow and NumPy for the image scripts.

```sh
python3 modeling/frog/textures.py
blender -b --factory-startup -P modeling/frog/build_frog.py
blender -b "modeling/frog/Red-eyed Tree Frog.blend" -P modeling/frog/render.py
python3 modeling/frog/card.py
```

## References

- External features and digit coloration. [University of Michigan Animal Diversity Web](https://animaldiversity.org/accounts/Agalychnis_callidryas/) and [species identification plate](https://biology.ed.ac.uk/sites/default/files/2024-06/Anuran%20Davis%202003.pdf).
- Visceral anatomy. [Carolina Biological dissection guide](https://knowledge.carolina.com/discipline/life-science/anatomy-and-physiology/frog-dissection/).
- Skeleton and folded hindlimb anatomy. [University of New South Wales vertebrate zoology manual](https://www.coursearchive.unsw.edu.au/documents/science/BIOS2061.pdf) and [Přikryl et al., pelvic and thigh musculature](https://pmc.ncbi.nlm.nih.gov/articles/PMC2667921/).
