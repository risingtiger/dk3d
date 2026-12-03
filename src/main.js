import { renderHome } from "./home.js";
import { mountIcons } from "./icons.js";
import { Lesson } from "./lesson/lesson.js";
import { lessons, routedLesson, specimenOf } from "./lessons.js";

renderHome(lessons);
mountIcons();
// One lesson per page load. Picking another lesson reloads the page (see Lesson.showScreen).
const lesson = routedLesson() ?? lessons[0];
new Lesson(lesson, specimenOf(lesson)).start();
