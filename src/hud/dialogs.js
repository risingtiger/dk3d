const $ = (id) => document.getElementById(id);

const credits =
  '<p>The nature playlist mixes three pieces by Kevin MacLeod (Incompetech): <a href="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN2000004">Island Meet and Greet</a>, <a href="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1400011">Monkeys Spinning Monkeys</a>, and <a href="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1200022">Beachfront Celebration</a>. The island and beach mixes include excerpts of <a href="https://freesound.org/people/myLoop/sounds/852108/">Sailboat Bow by myLoop</a>. These works use <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. The flute piece includes the Yellowstone mountain bluebird recording credited below. We adjusted levels and faded the recordings into the music.</p>' +
  '<p>Music by Kevin MacLeod (Incompetech), re-encoded as MP3. <a href="https://www.incompetech.com/music/royalty-free/index.html?isrc=USUAN1400037">Carefree</a>, <a href="https://incompetech.com/music/royalty-free/index.html?Search=Search&amp;isrc=USUAN1100382">Cherry Blossom</a>, and <a href="https://incompetech.com/music/royalty-free/index.html?Search=Search&amp;isrc=USUAN1300011">Local Forecast – Slower</a> are licensed under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p>' +
  '<p>Game sounds are nature recordings. The water drops, frog, wind, wing flutter, and splash are from <a href="https://bigsoundbank.com/">BigSoundBank</a> (<a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a>). One bluebird call is <a href="https://commons.wikimedia.org/wiki/File:Sialia_currucoides_-_Mountain_Bluebird_XC254429.mp3">Mountain Bluebird XC254429</a> by Jonathon Jongsma (<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>). The other bluebird calls, the bluebird song, and the bear are from the <a href="https://commons.wikimedia.org/wiki/File:Yellowstone_sound_library_-_Mountain_Bluebird_-_001.mp3">Yellowstone sound library</a> by NPS &amp; MSU Acoustic Atlas / Jennifer Jerrett (public domain).</p>';

/** Viewer help that mentions only the tools this kind of specimen has. */
function helpFor(features, specimen) {
  const hasViews = specimen.layers.some((layer) => layer.views?.length);
  const tips = [
    hasViews
      ? "Choose a view and drag each word to its spot in the picture. Open a cutaway to peek inside. Use Zoom out to leave a close-up."
      : "Drag a word to the matching part of the animal. Match every word, then choose <strong>Next</strong> to go one layer deeper.",
    features.orbit
      ? "Drag the animal to turn it. Pinch or scroll to zoom. Use two fingers, a right drag, or the hand tool to pan."
      : "Drag the picture to move it. Pinch or scroll to zoom.",
  ];
  if (!hasViews || specimen.layers.length > 1)
    tips.push(features.parts
      ? "Use an eye button to show or hide a system. Open its row to change opacity or inspect individual parts."
      : "Use an eye button to show or hide a layer.");
  if (features.parts)
    tips.push(
      "Select a part and choose <strong>Isolate &amp; focus</strong> to see it up close. Close the isolation label to restore your view.",
    );
  if (features.cutaway)
    tips.push(
      "Choose <strong>Cutaway</strong>, pick a system to reveal, and slide the opening along the body. The word game pauses in cutaway.",
    );
  return `<h2>Explore the specimen</h2><ul>${tips.map((tip) => `<li>${tip}</li>`).join("")}</ul>`;
}

/** The field guide and viewer help dialogs. */
export function bindDialogs(specimen, features) {
  const dialog = $("dialog");
  const open = (kicker, html) => {
    $("dialog-kicker").textContent = kicker;
    $("dialog-body").innerHTML = html;
    dialog.setAttribute("aria-label", kicker);
    dialog.showModal();
  };
  $("dialog-close").onclick = () => dialog.close();
  // A click on the backdrop, outside the dialog's box, closes it.
  dialog.addEventListener("click", (event) => {
    if (event.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom)
      dialog.close();
  });
  $("guide").onclick = () => open("Field guide", specimen.guide + credits);
  $("help").onclick = () => open("Viewer help", helpFor(features, specimen));
  return dialog;
}
