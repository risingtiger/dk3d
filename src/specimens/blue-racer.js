import catalog from "../../modeling/anatomy.json";
import readingLabels from "../../modeling/reading-labels.json";

export default {
  id: "racer",
  catalog,
  readingLabels,
  model: "/models/blue-racer.glb",
  poster: "/models/blue-racer.png",
  previews: "/models",
  sectionParts: ["dorsal_scales", "ventral_scutes", "head_shields"],
  sectionLabel: "Head to tail",
  target: [0, 0.73, 0],
  viewOffset: [-1.91, 14.08, 10.83],
  frameWidth: 10.85,
  frameHeight: 5,
  cutPosition: 25,
  notes: [
    "A blue racer has smooth, overlapping scales. Broad belly plates, called scutes, help it grip the ground.",
    "Muscles on opposite sides shorten in turn, bending the body into the curves that carry a snake forward.",
    "The spinal cord runs through a tunnel in the backbone. Paired nerves branch out along the body.",
    "The right lung stretches lengthwise through the narrow body. Its front portion exchanges gases, and the rear forms an air sac.",
    "Each pair of ribs attaches to a vertebra. The ribs have free ends, leaving room for the body to expand.",
  ],
  guide:
    '<h2>Blue racer</h2><em>Coluber constrictor foxii</em><p>Look for the dark mask around the eyes, the pale chin, and the blue-green flanks. This fast-moving, nonvenomous snake lives in parts of the Great Lakes region.</p><dl><div><dt>Family</dt><dd>Colubridae</dd></div><div><dt>Adult length</dt><dd>Up to about 1.5 metres</dd></div><div><dt>Habitats</dt><dd>Prairies, savannas, and open woods</dd></div></dl><p>This illustrated specimen uses simplified anatomy. Colors distinguish structures that can be difficult to see inside a living animal.</p><a href="https://www.ontario.ca/page/blue-racer-recovery-strategy" target="_blank" rel="noreferrer">Species account · Ontario</a> &nbsp; <a href="https://www.msdvetmanual.com/exotic-and-laboratory-animals/reptiles/overview-of-reptiles" target="_blank" rel="noreferrer">Reptile anatomy · MSD</a>',
};
