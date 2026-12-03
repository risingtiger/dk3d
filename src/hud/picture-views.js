import { icon } from "../icons.js";

/** The same view choices are reachable on the play screen and inside its explorer. */
export class PictureViews {
  constructor(lesson) {
    this.lesson = lesson;
    this.bars = ["picture-views", "explorer-views"].map((id) => document.getElementById(id));
    for (const bar of this.bars) {
      bar.onclick = (event) => {
        const button = event.target.closest("button[data-view]");
        if (!button) return;
        const id = button.dataset.view || null;
        const targetView = id === lesson.state.pictureView ? null : id;
        if (targetView !== lesson.state.pictureView && lesson.hud.contains(bar)) {
          // The explorer covers the stern on small screens.
          document.getElementById("close-explorer").click();
        }
        lesson.selectPictureView(targetView);
        // Zooming changes the toolbar to a return button. Keep keyboard focus in it.
        if (!bar.contains(button) && bar.getClientRects().length) {
          const target = bar.querySelector('button[aria-pressed="true"]') ?? bar.querySelector("button");
          target?.focus({ preventScroll: true });
        }
      };
    }
  }

  render() {
    const { lesson } = this;
    const layer = lesson.pictureLayer;
    const visible = Boolean(layer?.views.length);
    const active = layer?.views.find((view) => view.id === lesson.state.pictureView);
    document.getElementById("viewport").classList.toggle("with-picture-views", visible);
    for (const bar of this.bars) {
      bar.hidden = !visible;
      if (!visible) continue;
      const detail = active?.kind === "zoom";
      const key = detail ? active.id : layer.id;
      if (bar.dataset.scope !== key) {
        bar.dataset.scope = key;
        bar.replaceChildren();
        const add = (id, name, symbol, title) => {
          const button = document.createElement("button");
          button.type = "button";
          button.dataset.view = id ?? "";
          button.innerHTML = icon(symbol);
          button.append(document.createTextNode(name));
          button.title = title;
          button.setAttribute("aria-label", name);
          bar.append(button);
        };
        if (detail) {
          add(lesson.returnView, "Zoom out", "left", "Go back to the previous view");
          const name = document.createElement("strong");
          name.textContent = active.name;
          bar.append(name);
        } else {
          add(null, layer.name, "layers", "See " + layer.name.toLowerCase());
          for (const view of layer.views) {
            const zoom = view.kind === "zoom";
            add(view.id, view.name, zoom ? "zoomIn" : "cut", (zoom ? "Zoom into " : "Open or close ") + view.name);
          }
        }
      }
      for (const button of bar.querySelectorAll("button")) {
        button.disabled = !lesson.ready || lesson.advance.changing;
        if (!detail) {
          button.setAttribute("aria-pressed", button.dataset.view === (active?.id ?? ""));
          const done = lesson.words.done.has(button.dataset.view || layer.id);
          button.classList.toggle("matched", done);
          button.setAttribute("aria-description", done ? "All words matched" : button.title);
        }
      }
    }
  }
}
