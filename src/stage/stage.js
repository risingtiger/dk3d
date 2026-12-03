import * as THREE from "three/webgpu";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

/**
 * A WebGPU view of a specimen through an orthographic camera that the learner can move and zoom.
 * Each kind of specimen art has a subclass that fills the scene and shows the lesson state:
 * `ModelStage` for a layered 3D model and `PictureStage` for stacked 2D pictures.
 *
 * The lesson and the word game talk to every stage through the same members:
 * - `load()` builds the renderer and the scene and resolves with the renderer backend's name.
 * - `update(state)` shows the layers and parts that the anatomy state asks for. `topLayer` is
 *   then the outermost layer in view.
 * - `capture(state)`, `fit()`, `zoomBy()`, `project()`, `resize()` and `frozen` work the camera.
 * - `offers(card, layer)`, `match(card, layer, event)` and `shows(hit)` place word cards.
 * - `features` lists the extra tools this kind of specimen supports.
 */
export class Stage {
  /** Tools beyond showing and hiding whole layers. Subclasses switch on what they support. */
  static features = { orbit: false, parts: false, cutaway: false };

  /**
   * @param {HTMLElement} element The element the canvas fills.
   * @param {object} specimen The normalized specimen (see `specimen.js`).
   * @param {{active(): boolean, draw(): void}} callbacks `active` pauses drawing while the lesson is
   *   off screen. `draw` runs after each drawn frame, for overlays that follow the camera.
   * @param {object} view Where the camera starts and how much of the world must fit in the view.
   */
  constructor(element, specimen, callbacks, view) {
    this.element = element;
    this.specimen = specimen;
    this.callbacks = callbacks;
    this.view = {
      minZoom: 0.35,
      maxZoom: 160,
      ...view,
      target: new THREE.Vector3(...view.target),
      offset: new THREE.Vector3(...view.offset),
    };
    this.camera = new THREE.OrthographicCamera(-6, 6, 3, -3, 0.015, 90);
    this.scene = new THREE.Scene();
    this.topLayer = null;
    this.dirty = true;
    // While set, the camera holds still so that captured frames keep matching the live view.
    this.frozen = false;
    this.placeCamera();
  }

  get features() {
    return this.constructor.features;
  }

  get canvas() {
    return this.renderer.domElement;
  }

  /** Words for the loading status, such as "Loading model". */
  get loadingLabel() {
    return "Loading";
  }

  /** The canvas label for assistive technology. */
  get description() {
    return this.specimen.name;
  }

  /**
   * Build the renderer and the scene. `progress(fraction)` reports loading progress from 0 to 1
   * when it is known. Resolves with "WebGPU" or "WebGL 2".
   */
  async load(progress = () => {}) {
    const renderer = new THREE.WebGPURenderer({
      antialias: true,
      alpha: true,
      powerPreference: "high-performance",
    });
    this.renderer = renderer;
    await renderer.init();
    renderer.setClearColor(0x000000, 0);
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2.5));
    this.element.append(renderer.domElement);
    renderer.domElement.setAttribute("aria-label", this.description);
    this.controls = this.createControls();
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(this.element);
    this.resize();
    await this.populate(progress);
    this.controls.update();
    await renderer.setAnimationLoop(() => this.frame());
    // The caller keeps its poster up until the GPU has completed this first draw.
    await renderer.compileAsync(this.scene, this.camera);
    renderer.render(this.scene, this.camera);
    this.dirty = true;
    return renderer.backend.isWebGPUBackend ? "WebGPU" : "WebGL 2";
  }

  /** Configure the renderer and fill the scene. */
  async populate() {}

  createControls() {
    const controls = new OrbitControls(this.camera, this.canvas);
    controls.target.copy(this.view.target);
    controls.enableDamping = true;
    controls.dampingFactor = 0.15;
    controls.zoomToCursor = true;
    controls.minZoom = this.view.minZoom;
    controls.maxZoom = this.view.maxZoom;
    controls.rotateSpeed = 0.72;
    controls.addEventListener("change", () => {
      this.dirty = true;
    });
    return controls;
  }

  frame() {
    if (!this.callbacks.active()) return;
    if (!this.frozen) this.controls.update();
    if (!this.dirty) return;
    this.dirty = false;
    this.renderer.render(this.scene, this.camera);
    this.callbacks.draw();
  }

  resize() {
    const w = this.element.clientWidth,
      h = this.element.clientHeight;
    if (!(w && h && this.renderer)) return;
    const { frameWidth, frameHeight } = this.view;
    const worldWidth = Math.max(frameWidth, (frameHeight * w) / h);
    Object.assign(this.camera, {
      left: -worldWidth / 2,
      right: worldWidth / 2,
      top: (worldWidth * h) / w / 2,
      bottom: (-worldWidth * h) / w / 2,
    });
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h, false);
    this.dirty = true;
  }

  /** Show the layers and parts that `state` asks for, and set `topLayer`. */
  update() {}

  /** Draw the specimen as `state` describes it and return the canvas, ready to be copied. */
  capture(state) {
    this.update(state);
    this.renderer.render(this.scene, this.camera);
    return this.canvas;
  }

  // ---------- Camera ----------

  get zoomPercent() {
    return Math.round(this.camera.zoom * 100);
  }

  placeCamera() {
    this.camera.position.copy(this.view.target).add(this.view.offset);
    this.camera.lookAt(this.view.target);
  }

  zoomBy(factor) {
    this.camera.zoom = THREE.MathUtils.clamp(
      this.camera.zoom * factor,
      this.view.minZoom,
      this.view.maxZoom,
    );
    this.camera.updateProjectionMatrix();
    this.dirty = true;
  }

  /** What a one-finger or left-button drag does: "orbit" or "pan". */
  action(mode) {
    const pan = mode === "pan";
    this.controls.mouseButtons.LEFT = pan ? THREE.MOUSE.PAN : THREE.MOUSE.ROTATE;
    this.controls.touches.ONE = pan ? THREE.TOUCH.PAN : THREE.TOUCH.ROTATE;
  }

  /** Return to the starting view. */
  fit() {
    this.controls.reset();
    this.placeCamera();
    this.controls.target.copy(this.view.target);
    this.camera.zoom = 1;
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.dirty = true;
  }

  /** Where a world point appears on the stage, in CSS pixels, or null when it is out of view. */
  project(point) {
    const clip = point.clone().project(this.camera);
    if (Math.abs(clip.x) > 1 || Math.abs(clip.y) > 1 || Math.abs(clip.z) > 1)
      return null;
    return {
      x: ((clip.x + 1) * this.element.clientWidth) / 2,
      y: ((1 - clip.y) * this.element.clientHeight) / 2,
    };
  }

  /** A client point as normalized device coordinates, or null when it is off the stage. */
  toDevice(clientX, clientY) {
    const { left, top, width, height } = this.element.getBoundingClientRect();
    if (
      !width ||
      !height ||
      clientX < left ||
      clientX >= left + width ||
      clientY < top ||
      clientY >= top + height
    )
      return null;
    return {
      x: (2 * (clientX - left)) / width - 1,
      y: 1 - (2 * (clientY - top)) / height,
    };
  }

  // ---------- Word game ----------

  /** Whether a word card's part is in view, so the card can be played. */
  offers() {
    return true;
  }

  /**
   * Whether a word card dropped at a pointer event belongs where it landed on `layer`. Returns
   * null for a miss. A hit lists `anchors`, the world points the word's lines lead to, and can
   * suggest a world point for the word itself as `label`.
   */
  match() {
    return null;
  }

  /** Whether the part a placed word points to is still in view. */
  shows() {
    return true;
  }
}
