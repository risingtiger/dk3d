/** Fill the home screen with a card for each lesson. */
export function renderHome(lessons) {
  const template = document.getElementById("lesson-card");
  const list = document.getElementById("lesson-list");
  list.replaceChildren(
    ...lessons.map((lesson) => {
      const card = template.content.cloneNode(true);
      const play = card.querySelector(".lesson-play");
      play.href = lesson.href;
      play.setAttribute("aria-label", "Play " + lesson.name);
      card.querySelector("img").src = lesson.image;
      card.querySelector(".lesson-kind").textContent = lesson.kind;
      card.querySelector(".lesson-name").textContent = lesson.name;
      const settings = card.querySelector(".lesson-settings");
      if (lesson.settingsHref) {
        settings.href = lesson.settingsHref;
        const label = lesson.settingsLabel ?? "Layers & sound";
        settings.querySelector("span").textContent = label;
        settings.setAttribute("aria-label", label + " for " + lesson.name);
      } else {
        settings.remove();
      }
      return card;
    }),
  );
}
