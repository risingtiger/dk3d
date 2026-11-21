import catalog from "../../modeling/frog/anatomy.json";
import readingLabels from "../../modeling/frog/reading-labels.json";

const directory = "/models/red-eyed-tree-frog";
export default {
  id: "frog",
  catalog,
  readingLabels,
  model: directory + "/frog.glb",
  poster: directory + "/plate.png",
  previews: directory,
  sectionParts: ["mantle", "belly"],
  organWindowRadius: 0.84,
  sectionLabel: "Snout to rump",
  target: [-0.25, 1.07, 0.1],
  viewOffset: [-7, 3.95, 10],
  frameWidth: 6.34,
  frameHeight: 3.92,
  cutPosition: 40,
  notes: [
    "Find the round disc behind each eye. It is the eardrum. The broad discs at the tips of the fingers and toes help the frog cling to leaves.",
    "Trace a hind leg from the hip to the knee and back to the ankle. The folded leg can extend rapidly when the frog jumps.",
    "Follow a sciatic nerve from the spine into a hind leg. Its branches carry signals between the leg and the spinal cord.",
    "The heart has two atria and one ventricle. Open a window near 40% of the way from snout to rump, then fade the near lung to see the heart.",
    "Look between the two long pelvic bones for the slender urostyle. It lies behind the last vertebra and points toward the rump.",
  ],
  guide:
    '<h2>Red-eyed tree frog</h2><em>Agalychnis callidryas</em><p>When this rainforest frog folds its limbs against its body, much of its blue-and-cream flank pattern disappears. Rotate the frog to find the flash of orange under its feet.</p><dl><div><dt>Habitat</dt><dd>Humid forests from southern Mexico into Central America</dd></div><div><dt>Modeled adult</dt><dd>6.5 cm from snout to rump</dd></div><div><dt>Digits</dt><dd>Four fingers on each hand and five toes on each foot</dd></div></dl><p>The inner layers illustrate an adult frog body plan. Colors and fine structures have been emphasized for learning.</p><a href="https://animaldiversity.org/accounts/Agalychnis_callidryas/" target="_blank" rel="noreferrer">Species account · University of Michigan</a> &nbsp; <a href="https://knowledge.carolina.com/discipline/life-science/anatomy-and-physiology/frog-dissection/" target="_blank" rel="noreferrer">Frog anatomy · Carolina Biological</a>',
};
