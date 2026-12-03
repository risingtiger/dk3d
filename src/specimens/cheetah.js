import catalog from "../../modeling/cheetah/anatomy.json";
import readingLabels from "../../modeling/cheetah/reading-labels.json";

const directory = "/models/cheetah";

export default {
  id: "cheetah",
  catalog,
  readingLabels,
  model: directory + "/cheetah.glb",
  poster: directory + "/plate.png",
  previews: directory,
  sectionParts: ["face_fur", "coat", "tail"],
  sectionLabel: "Nose to tail",
  organWindowRadius: 0.8,
  target: [-0.05, 1.85, -0.2],
  viewOffset: [-0.85, 2, 13],
  frameWidth: 6.88,
  frameHeight: 3.8,
  cutPosition: 27,
  notes: [
    "Follow the spots from the shoulder to the tail. Near the tip they give way to dark rings. Each cheetah has its own pattern.",
    "Trace the calf to the pale tendon behind the ankle. A tendon carries the pull of a contracting muscle to a bone.",
    "Follow a sciatic nerve from the pelvis down a hind leg. Its branches carry signals to muscles and bring sensory information back.",
    "Open an organ window at 27%, then fade the left lung. Look for the pointed tip of the heart low in the chest.",
    "Find the vertebrae between the ribs and the pelvis. Bending and extending this part of the spine helps the cheetah lengthen its stride.",
  ],
  guide:
    '<h2>Cheetah</h2><em>Acinonyx jubatus</em><p>All four paws can leave the ground during a gallop. In this extended phase, one forepaw reaches ahead of the nose while the tail curves behind the hips. Turn the model to see how far apart the two hind paws are.</p><dl><div><dt>Family</dt><dd>Felidae</dd></div><div><dt>Modeled adult</dt><dd>About 1.3 metres from nose to rump</dd></div><div><dt>Look for</dt><dd>Black tear marks, a deep chest and a ringed tail</dd></div></dl><p>The internal organs follow a felid body plan. Tissue colors and fine branches are illustrated for learning.</p><a href="https://cheetah.org/learn/about-cheetahs/" target="_blank" rel="noreferrer">Species guide · Cheetah Conservation Fund</a><p>Photographic coat textures adapted from <a href="https://commons.wikimedia.org/wiki/File:Female_Cheetah_%2852655913086%29.jpg" target="_blank" rel="noreferrer">Andy Morffew</a> (<a href="https://creativecommons.org/licenses/by/2.0/" target="_blank" rel="noreferrer">CC BY 2.0</a>) and <a href="https://commons.wikimedia.org/wiki/File:Cheetah_portrait_side.jpg" target="_blank" rel="noreferrer">Bilby</a> (<a href="https://creativecommons.org/licenses/by/3.0/" target="_blank" rel="noreferrer">CC BY 3.0</a>).</p>',
};
