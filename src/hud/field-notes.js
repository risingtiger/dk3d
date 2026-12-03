const $ = (id) => document.getElementById(id);
const pad = (n) => String(n).padStart(2, "0");

/** The field note pager in the layer explorer, with one note for each layer. */
export class FieldNotes {
  constructor(layers) {
    this.layers = layers;
    this.index = 0;
    $("prev-note").onclick = () => this.show(this.index - 1);
    $("next-note").onclick = () => this.show(this.index + 1);
    this.show(0);
  }

  show(index) {
    const count = this.layers.length;
    this.index = (index + count) % count;
    $("note-page").textContent = `${pad(this.index + 1)} / ${pad(count)}`;
    $("note-text").textContent = this.layers[this.index].note ?? "";
  }

  showLayer(id) {
    this.show(Math.max(0, this.layers.findIndex((layer) => layer.id === id)));
  }
}
