import * as THREE from "three/webgpu";
import { animatePictureChange } from "./picture-transitions.js";
import { createZoomFocus } from "./zoom-focus.js";
import { Stage } from "./stage.js";

// World units per picture pixel. A 1536 × 1024 picture is 15.36 × 10.24 units across.
const SCALE = 0.01;
// Room around the picture in the starting view.
const MARGIN = 1.02;
// How far the picture can be magnified. Beyond this the pixels show.
const MAX_ZOOM = 8;
// Zones are this much bigger than drawn, to forgive small fingers.
const HIT_PADDING = 1.15;
// How close, in screen pixels (about a finger's width), a drop must land to the right part.
const DROP_REACH = 70;
const debug = new URLSearchParams(location.search).has("debug");

/**
 * A specimen drawn as a stack of 2D pictures, one per layer, all the same size and pose. Each
 * picture is a textured plane facing the camera, so it pans and zooms like a 3D specimen but does
 * not turn. Word cards name zones in picture pixels (see `pictures/README.md`).
 */
export class PictureStage extends Stage {
  static features = { orbit: false, parts: false, cutaway: false };

  constructor(element, specimen, callbacks) {
    const [width, height] = specimen.size;
    super(element, specimen, callbacks, {
      target: [0, 0, 0],
      offset: [0, 0, 20],
      frameWidth: width * SCALE * MARGIN,
      frameHeight: height * SCALE * MARGIN,
      minZoom: 0.5,
      maxZoom: MAX_ZOOM,
    });
    this.width = width;
    this.height = height;
    this.planes = [];
    this.viewPlanes = new Map();
  }

  get loadingLabel() {
    return "Loading pictures";
  }

  get description() {
    return "Pan and zoom the illustrated " + this.specimen.name.toLowerCase();
  }

  async populate(progress) {
    const { renderer, specimen } = this;
    // The pictures are finished art, so their colors pass through untouched.
    renderer.toneMapping = THREE.NoToneMapping;
    const loader = new THREE.TextureLoader();
    let loaded = 0;
    const plates = specimen.layers.flatMap((layer) => [layer, ...layer.views]);
    if (plates.some((plate) => plate.kind === "zoom")) {
      try {
        this.zoomFocus = await createZoomFocus(this);
      } catch (error) {
        console.warn("Using the illustrated zoom locator", error);
      }
    }
    const anisotropy = renderer.getMaxAnisotropy?.() ?? 8;
    const meshes = await Promise.all(plates.map(async (plate) => {
      const texture = await loader.loadAsync(plate.image);
      progress(++loaded / plates.length);
      const [x, y, w, h] = plate.rect ?? [0, 0, this.width, this.height];
      if (texture.image.width !== w || texture.image.height !== h)
        console.warn(`${plate.image} does not match its ${w} × ${h} picture area.`);
      texture.colorSpace = THREE.SRGBColorSpace;
      texture.anisotropy = anisotropy;
      const material = new THREE.MeshBasicNodeMaterial({
        map: texture, transparent: true, depthTest: false, depthWrite: false,
      });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w * SCALE, h * SCALE), material);
      mesh.position.copy(this.toWorld({ x: x + w / 2, y: y + h / 2 }));
      if (debug) {
        const outlines = this.zoneOutlines(specimen.words[plate.id] ?? []);
        // All hit zones, including cutaways, use the full illustration's coordinates.
        outlines.position.copy(mesh.position).negate();
        mesh.add(outlines);
      }
      mesh.visible = false;
      this.scene.add(mesh);
      return [plate.id, mesh];
    }));
    const byId = new Map(meshes);
    this.planes = specimen.layers.map((layer, index) => {
      const mesh = byId.get(layer.id);
      mesh.renderOrder = specimen.layers.length - index;
      for (const view of layer.views) {
        const overlay = byId.get(view.id);
        overlay.renderOrder = specimen.layers.length + 1;
        this.viewPlanes.set(view.id, overlay);
      }
      return { layer, mesh };
    });
    if (debug) this.logPicturePoints();
  }

  createControls() {
    const controls = super.createControls();
    // A flat picture pans with one finger or the left button, and never turns.
    controls.enableRotate = false;
    controls.mouseButtons.LEFT = THREE.MOUSE.PAN;
    controls.touches.ONE = THREE.TOUCH.PAN;
    controls.addEventListener("change", () => this.keepInView());
    return controls;
  }

  /** Every drag pans a picture, so there is no orbit mode to choose. */
  action() {}

  /** Keep the middle of the view over the picture, so it can't be lost off screen. */
  keepInView() {
    const { target } = this.controls;
    const halfWidth = (this.width * SCALE) / 2,
      halfHeight = (this.height * SCALE) / 2;
    const dx = THREE.MathUtils.clamp(target.x, -halfWidth, halfWidth) - target.x;
    const dy = THREE.MathUtils.clamp(target.y, -halfHeight, halfHeight) - target.y;
    if (!dx && !dy) return;
    target.x += dx;
    target.y += dy;
    this.camera.position.x += dx;
    this.camera.position.y += dy;
  }

  /**
   * Show the outermost visible picture. A layer beneath it shows only where the pictures above
   * it are faded, because each picture paints the whole animal.
   */
  update(state) {
    let covered = false;
    this.topLayer = null;
    let view;
    for (const { layer, mesh } of this.planes) {
      const { visible, opacity } = state.layers[layer.id];
      mesh.visible = !covered && visible && opacity > 0.001;
      if (!mesh.visible) continue;
      if (!this.topLayer) {
        this.topLayer = layer.id;
        view = layer.views.find((item) => item.id === state.pictureView);
      }
      mesh.material.opacity = opacity;
      mesh.visible = view?.kind !== "zoom";
      if (debug && mesh.children.length) mesh.children[0].visible = !view;
      covered = opacity >= 0.999 || view?.kind === "zoom";
    }
    for (const [id, mesh] of this.viewPlanes) mesh.visible = id === view?.id;
    this.wordScope = view?.id ?? this.topLayer;
    if (view?.kind === "zoom" && this.activeView?.kind !== "zoom") {
      this.overviewCamera = { target: this.controls.target.clone(), zoom: this.camera.zoom };
      this.fit();
    } else if (view?.kind !== "zoom" && this.overviewCamera) {
      const { target, zoom } = this.overviewCamera;
      this.fit();
      this.controls.target.copy(target);
      this.camera.position.copy(target).add(this.view.offset);
      this.camera.zoom = zoom;
      this.camera.updateProjectionMatrix();
      this.controls.update();
      this.overviewCamera = null;
    }
    this.activeView = view;
    this.canvas.setAttribute("aria-label", view?.name ?? this.description);
    this.dirty = true;
  }

  /** Keep the full artwork for travel so a camera move can reveal pixels outside its starting frame. */
  travelPlate(includeBase = false) {
    const view = this.activeView;
    const art = document.createElement("canvas");
    art.width = this.width;
    art.height = this.height;
    const ctx = art.getContext("2d");
    for (const { mesh } of [...this.planes].reverse()) {
      if (!mesh.visible) continue;
      ctx.globalAlpha = mesh.material.opacity;
      ctx.drawImage(mesh.material.map.image, 0, 0);
    }
    let base;
    if (includeBase) {
      base = art.cloneNode();
      base.getContext("2d").drawImage(art, 0, 0);
    }
    if (view) {
      ctx.globalAlpha = 1;
      ctx.drawImage(this.viewPlanes.get(view.id).material.map.image,
        ...(view.rect ?? [0, 0, this.width, this.height]));
    }
    this.camera.updateMatrixWorld();
    const corner = this.toWorld({ x: 0, y: 0 }).project(this.camera);
    const frame = [(corner.x + 1) * this.element.clientWidth / 2,
      (1 - corner.y) * this.element.clientHeight / 2,
      this.width * this.screenScale, this.height * this.screenScale];
    return { art, base, frame, view };
  }

  travel(next, interrupted, changeView, onCue) {
    const from = this.travelPlate(this.activeView?.kind === "cutaway" && next?.kind === "cutaway");
    changeView();
    return animatePictureChange(this, from, this.travelPlate(), interrupted, onCue);
  }

  // ---------- Picture coordinates ----------

  /** A picture pixel as a world point on the picture plane. */
  toWorld({ x, y }) {
    return new THREE.Vector3((x - this.width / 2) * SCALE, (this.height / 2 - y) * SCALE, 0);
  }

  /** The picture pixel under a client point, or null when the point is off the stage. */
  toPicture(clientX, clientY) {
    const device = this.toDevice(clientX, clientY);
    if (!device) return null;
    this.camera.updateMatrixWorld();
    const world = new THREE.Vector3(device.x, device.y, 0).unproject(this.camera);
    return { x: world.x / SCALE + this.width / 2, y: this.height / 2 - world.y / SCALE };
  }

  /** Screen pixels per picture pixel at the current zoom. */
  get screenScale() {
    const worldWidth = (this.camera.right - this.camera.left) / this.camera.zoom;
    return (this.element.clientWidth / worldWidth) * SCALE;
  }

  // ---------- Word game ----------

  /**
   * A drop counts when it lands within `DROP_REACH` screen pixels of the card's zones, unless it is
   * clearly on a different part: the right part is much farther away than another card's part.
   * A bigger part around the right part (the head around the eye) doesn't count as a different part.
   */
  match(card, layer, { clientX, clientY }) {
    const point = this.toPicture(clientX, clientY);
    if (!point) return null;
    const scale = this.screenScale;
    const reach = (zones) => scale * Math.min(Infinity, ...zones.map((z) => zoneDistance(z, point, HIT_PADDING)));
    const target = reach(card.zones);
    if (target > DROP_REACH) return null;
    const surrounds = (zone) => card.zones.some((own) => zoneDistance(zone, own, 1) === 0);
    const nearestOther = Math.min(
      Infinity,
      ...(this.specimen.words[layer] ?? [])
        .filter((other) => other !== card)
        .map((other) => reach(other.zones.filter((zone) => !surrounds(zone)))),
    );
    if (target > nearestOther + DROP_REACH / 2) return null;
    return {
      anchors: (card.points ?? card.zones).map((p) => this.toWorld(p)),
      label: card.label && this.toWorld(card.label),
    };
  }

  // ---------- Authoring (open the lesson with ?debug) ----------

  zoneOutlines(cards) {
    const group = new THREE.Group();
    // Transparent, so the outlines sort after the pictures (opaque objects always draw first).
    const material = new THREE.LineBasicNodeMaterial({
      color: 0xffd447,
      transparent: true,
      depthTest: false,
    });
    for (const { zones } of cards)
      for (const zone of zones) {
        const rx = zone.rx ?? zone.r,
          ry = zone.ry ?? zone.r,
          angle = ((zone.angle ?? 0) * Math.PI) / 180;
        // WebGPU has no line loops, so the last point closes the outline.
        const points = Array.from({ length: 49 }, (_, i) => {
          const t = (i / 48) * Math.PI * 2;
          const x = rx * Math.cos(t),
            y = ry * Math.sin(t);
          return this.toWorld({
            x: zone.x + x * Math.cos(angle) - y * Math.sin(angle),
            y: zone.y + x * Math.sin(angle) + y * Math.cos(angle),
          });
        });
        const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), material);
        line.renderOrder = 100;
        group.add(line);
      }
    return group;
  }

  logPicturePoints() {
    this.canvas.addEventListener("pointerdown", (event) => {
      const point = this.toPicture(event.clientX, event.clientY);
      if (point) console.info(`Picture point x: ${Math.round(point.x)}, y: ${Math.round(point.y)}`);
    });
  }
}

/** How far picture point `p` lies outside a circle or rotated ellipse, in picture pixels; 0 inside. */
function zoneDistance(zone, p, padding) {
  const rx = (zone.rx ?? zone.r) * padding;
  const ry = (zone.ry ?? zone.r) * padding;
  const a = -((zone.angle ?? 0) * Math.PI) / 180;
  const dx = p.x - zone.x,
    dy = p.y - zone.y;
  const lx = dx * Math.cos(a) - dy * Math.sin(a);
  const ly = dx * Math.sin(a) + dy * Math.cos(a);
  const k = Math.hypot(lx / rx, ly / ry);
  return k <= 1 ? 0 : Math.hypot(lx, ly) * (1 - 1 / k);
}
