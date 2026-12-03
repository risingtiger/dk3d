import lessonList from "../modeling/lessons.json";
import { assetUrl, loadSpecimen } from "./specimen.js";

const profiles = import.meta.glob("./specimens/*.js", { eager: true, import: "default" });
const profileOf = (lesson) => profiles[`./specimens/${lesson.id}.js`];

/** The lessons on the home screen, in order. Each one has a profile in `src/specimens/`. */
export const lessons = lessonList
  .filter(profileOf)
  .map((lesson) => ({ ...lesson, image: assetUrl(lesson.image) }));

/** The lesson the address points to, on its play screen or its layer explorer. */
export const routedLesson = () =>
  lessons.find((lesson) => location.hash === lesson.href || location.hash === lesson.settingsHref);

export const specimenOf = (lesson) => loadSpecimen(lesson, profileOf(lesson));
