const zone = (x, y, rx, ry) => ({ x, y, rx, ry });
const card = (word, zones, x, y) => ({ word, zones, points: [zones[0]], label: { x, y } });
const cabinZoomSound = ["galleon/quiet-bow-cabin.mp3"];

export default {
  id: "galleon",
  kind: "picture",
  directory: "/pictures/galleon",
  size: [1536, 1024],
  sounds: {
    correct: ["match.wav"],
    wrong: ["miss.wav"],
    fly: [],
    celebrate: ["galleon/bell-and-bow-water.mp3"],
    cutawayOpen: ["galleon/rope-under-tension.mp3"],
    cutawayClose: ["galleon/chest-latches.mp3"],
    zoomIn: cabinZoomSound,
    zoomOut: cabinZoomSound,
  },
  layers: [
    {
      id: "ship",
      name: "Whole ship",
      color: "#438f87",
      image: "ship.webp",
      preview: "card.webp",
      words: [
        card("Sail", [zone(694, 562, 88, 87), zone(323, 627, 59, 65), zone(1191, 481, 50, 40), zone(1171, 321, 63, 40), zone(772, 188, 70, 48), zone(763, 330, 107, 70), zone(391, 402, 86, 54), zone(420, 287, 64, 37), zone(172, 563, 38, 49)], 547, 361),
        card("Flag", [zone(964, 71, 171, 28), zone(475, 188, 65, 24), zone(1223, 187, 75, 24), zone(1418, 422, 72, 53), zone(90, 515, 35, 14)], 1072, 40),
        card("Mast", [zone(805, 573, 14, 181), zone(414, 633, 12, 122), zone(1144, 625, 11, 95)], 986, 351),
        card("Hull", [zone(766, 878, 454, 57)], 288, 909),
      ],
      views: [
        {
          id: "cargo-hold",
          kind: "cutaway",
          material: "wood",
          name: "Cargo hold",
          image: "cargo-hold.webp",
          rect: [376, 834, 780, 122],
          note: "The hold is a room low in the ship. Sailors pack food and other goods here.",
          words: [
            card("Barrel", [zone(481, 907, 43, 38), zone(573, 911, 33, 33), zone(620, 907, 20, 27), zone(550, 875, 21, 16)], 421, 735),
            card("Box", [zone(726, 922, 42, 23), zone(824, 922, 40, 23), zone(776, 880, 44, 20)], 765, 744),
            card("Sack", [zone(963, 908, 40, 32), zone(1013, 923, 43, 24), zone(1066, 908, 40, 32)], 1077, 736),
          ],
        },
        {
          id: "great-cabin",
          kind: "zoom",
          name: "Great Cabin",
          image: "great-cabin.webp",
          // The light sweeps from the stern windows to the chart on the table.
          arrivalFocus: { from: [1005, 301], to: [808, 700] },
          focus: { x: 1360, y: 697, width: 150, height: 64 },
          note: "The captain could read a map and plan a trip here. The windows let light into the cabin.",
          words: [
            card("Map", [zone(808, 700, 332, 107)], 833, 887),
            card("Chair", [zone(162, 607, 83, 136)], 105, 449),
            card("Lamp", [zone(303, 141, 62, 113)], 130, 92),
            card("Window", [zone(808, 302, 95, 124), zone(452, 278, 53, 82), zone(627, 300, 57, 114), zone(995, 274, 63, 91), zone(1152, 253, 50, 62), zone(1310, 270, 52, 81), zone(315, 335, 38, 72)], 896, 122),
            card("Book", [zone(1295, 758, 91, 41)], 1400, 851),
          ],
        },
      ],
    },
  ],
  notes: ["Wind pushes on the sails to move the ship. Look for the tall masts that hold the sails up."],
  guide: "<h2>Galleon sailing ship</h2><p>This make-believe ship sails in the 1800s. Its tall stern and gold trim take after the galleons of earlier times.</p><p>Open the cargo hold to see what the ship carries. Zoom into the Great Cabin at the back of the ship to find the captain’s map.</p>" +
    '<h3>Sounds aboard the ship</h3><p>The opening hold uses an excerpt of <a href="https://freesound.org/people/iainmccurdy/sounds/645973/" target="_blank" rel="noreferrer">Sailing – Tightening Sheet</a> by iainmccurdy, licensed under <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>. The excerpt was trimmed, faded and level-adjusted for the game.</p>' +
    '<p>The celebration pairs <a href="https://freesound.org/people/Sojan/sounds/353232/" target="_blank" rel="noreferrer">two ship’s bell chimes by Sojan</a> with bow water recorded by myLoop. Both are CC0 field recordings.</p>' +
    '<p>The other three cues use CC0 recordings from Freesound: <a href="https://freesound.org/people/The_Frisbee_of_Peace/sounds/573650/" target="_blank" rel="noreferrer">chest latches by The_Frisbee_of_Peace</a>, <a href="https://freesound.org/people/falisca/sounds/660905/" target="_blank" rel="noreferrer">the bow cabin by falisca</a>, and <a href="https://freesound.org/people/myLoop/sounds/852108/" target="_blank" rel="noreferrer">wind and water at the bow by myLoop</a>.</p>',
};
