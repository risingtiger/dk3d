import * as THREE from "three/webgpu";
import {
  attribute,
  color,
  frontFacing,
  materialColor,
  uniform,
} from "three/tsl";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

export const layerOrder = ["skin", "muscles", "bones", "nerves", "organs"];
const exposed = {
  muscles: ["skin"],
  organs: ["skin", "muscles", "bones", "nerves"],
  nerves: ["skin", "muscles", "bones", "organs"],
  bones: ["skin", "muscles", "nerves", "organs"],
};

// A floating point studio map supplies broad reflections on the spectacle and scale rims.
function makeStudio() {
  const w = 256,
    h = 128,
    pixels = new Float32Array(w * h * 4);
  const lamps = [
    [new THREE.Vector3(-0.55, 0.8, 0.52).normalize(), 18, 2.7, [1, 0.92, 0.79]],
    [
      new THREE.Vector3(0.34, 0.55, -0.72).normalize(),
      24,
      3.6,
      [0.85, 0.95, 1],
    ],
    [new THREE.Vector3(0.82, 0.04, 0.38).normalize(), 48, 1.3, [0.85, 0.9, 1]],
  ];
  const dir = new THREE.Vector3();
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const phi = (x / w - 0.5) * Math.PI * 2,
        lat = (y / h - 0.5) * Math.PI;
      dir.set(
        Math.cos(phi) * Math.cos(lat),
        Math.sin(lat),
        Math.sin(phi) * Math.cos(lat),
      );
      const i = (y * w + x) * 4,
        sky = 0.15 + 0.27 * Math.max(0, dir.y);
      pixels.set([sky * 0.93, sky, sky * 0.98, 1], i);
      for (const [v, sharp, brightness, color] of lamps) {
        const value = brightness * Math.pow(Math.max(0, dir.dot(v)), sharp);
        for (let c = 0; c < 3; c++) pixels[i + c] += value * color[c];
      }
    }
  const tex = new THREE.DataTexture(
    pixels,
    w,
    h,
    THREE.RGBAFormat,
    THREE.FloatType,
  );
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.needsUpdate = true;
  return tex;
}

export class Viewer {
  constructor(stage, callbacks, specimen) {
    this.specimen = specimen;
    this.startTarget = new THREE.Vector3(...specimen.target);
    this.startOffset = new THREE.Vector3(...specimen.viewOffset);
    this.stage = stage;
    this.callbacks = callbacks;
    this.meshes = [];
    this.bounds = new Map();
    this.visibleMeshes = [];
    this.visibleParts = new Set();
    this.topLayer = null;
    this.raycaster = new THREE.Raycaster();
    this.center = uniform(0.25);
    this.halfWidth = uniform(0.07);
    this.lateralLimit = uniform(100);
    this.cutFlags = new Map();
    this.camera = new THREE.OrthographicCamera(-6, 6, 3, -3, 0.015, 90);
    this.scene = new THREE.Scene();
    this.dirty = true;
    this.restoring = null;
    this.camera.position.copy(this.startTarget).add(this.startOffset);
    this.camera.lookAt(this.startTarget);
  }

  async load() {
    const renderer = new THREE.WebGPURenderer({
      antialias: true,
      alpha: true,
      powerPreference: "high-performance",
    });
    this.renderer = renderer;
    await renderer.init();
    renderer.setClearColor(0x000000, 0);
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2.5));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    this.scene.environment = makeStudio();
    this.scene.environmentIntensity = 0.64;
    const sky = new THREE.HemisphereLight(0xecf5ff, 0xcabda2, 1.15);
    this.scene.add(sky);
    const key = new THREE.DirectionalLight(0xffead0, 2.15);
    key.position.set(-4, 8, 5);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight(0xd9f2ff, 1.73);
    rim.position.set(2, 5, -5);
    this.scene.add(rim);
    const fill = new THREE.DirectionalLight(0xfff3d9, 0.36);
    fill.position.set(4, 1, 1);
    this.scene.add(fill);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048);
    Object.assign(key.shadow.camera, {
      left: -6,
      right: 6,
      top: 5,
      bottom: -5,
      near: 0.1,
      far: 23,
    });
    key.shadow.normalBias = 0.008;
    key.shadow.bias = -0.0001;
    key.shadow.camera.updateProjectionMatrix();
    this.stage.append(renderer.domElement);
    renderer.domElement.setAttribute(
      "aria-label",
      "Rotate, pan, and zoom the three-dimensional " + this.specimen.name.toLowerCase(),
    );
    this.controls = new OrbitControls(this.camera, renderer.domElement);
    this.controls.target.copy(this.startTarget);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.15;
    this.controls.zoomToCursor = true;
    this.controls.minZoom = 0.35;
    this.controls.maxZoom = 160;
    this.controls.rotateSpeed = 0.72;
    this.controls.addEventListener("change", () => {
      this.dirty = true;
    });
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(this.stage);
    this.resize();
    const gltf = await new GLTFLoader().loadAsync(
      this.specimen.model,
      (e) => this.callbacks.progress(e),
    );
    const specimen = gltf.scene.children.find((o) => o.userData.id === this.specimen.id);
    if (!specimen?.userData.metersPerModelUnit)
      throw Error("Missing specimen scale");
    gltf.scene.scale.setScalar(1 / specimen.userData.metersPerModelUnit);
    this.scene.add(gltf.scene);
    gltf.scene.updateMatrixWorld(true);
    const attr = attribute("_section", "vec3");
    gltf.scene.traverse((mesh) => {
      if (!mesh.isMesh) return;
      const id = mesh.userData.partId;
      if (!id || !mesh.geometry.hasAttribute("_section"))
        throw Error("Missing specimen registration on " + mesh.name);
      const [, layer, part] = id.split(".");
      if (!this.cutFlags.has(layer)) this.cutFlags.set(layer, uniform(0));
      const flag = this.cutFlags.get(layer);
      const src = mesh.material;
      const m = new THREE.MeshStandardNodeMaterial({
        color: src.color,
        vertexColors: src.vertexColors,
        map: src.map,
        roughness: src.roughness,
        metalness: src.metalness,
        normalMap: src.normalMap,
        side: THREE.DoubleSide,
      });
      m.name = src.name;
      m.normalScale.copy(src.normalScale);
      if (m.map) m.map.anisotropy = 8;
      if (m.normalMap) m.normalMap.anisotropy = 8;
      // Coordinates are attached to the body, so orbiting or crossing another coil
      // never changes which piece of the specimen is being opened.
      const openingSurface = attr.y.greaterThan(-0.74).and(attr.z.lessThan(this.lateralLimit));
      const cut = attr.x
        .sub(this.center)
        .abs()
        .lessThan(this.halfWidth)
        .and(openingSurface);
      m.maskNode = flag.lessThan(0.5).or(cut.not());
      if (layer === "skin") {
        const innerSurface = frontFacing.select(materialColor, color(0xe3ceb1));
        const cutEdge = attr.x
          .sub(this.center)
          .abs()
          .sub(this.halfWidth)
          .abs()
          .lessThan(0.0005)
          .and(openingSurface)
          .and(flag.greaterThan(0.5));
        m.colorNode = cutEdge.select(color(0xe8cead), innerSurface);
      }
      mesh.material = m;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      this.meshes.push({ mesh, layer, part, material: m, baseOpacity: src.opacity });
      const box = new THREE.Box3().setFromObject(mesh);
      if (!this.bounds.has(part)) this.bounds.set(part, new THREE.Box3());
      this.bounds.get(part).union(box);
    });
    this.controls.update();
    this.backend = renderer.backend.isWebGPUBackend ? "WebGPU" : "WebGL 2";
    await renderer.setAnimationLoop(() => {
      if (!this.callbacks.active()) return;
      if (!this.frozen) this.controls.update();
      if (!this.dirty) return;
      this.dirty = false;
      renderer.render(this.scene, this.camera);
      this.callbacks.draw();
      this.updateAxes();
      this.callbacks.zoom(Math.round(this.camera.zoom * 100));
    });
    // Keep the actual plate in view until the GPU has completed its first draw.
    await renderer.compileAsync(this.scene, this.camera);
    renderer.render(this.scene, this.camera);
    document.querySelector("#poster").hidden = true;
    this.callbacks.loaded(this.backend);
    this.dirty = true;
  }

  resize() {
    const w = this.stage.clientWidth,
      h = this.stage.clientHeight;
    if (!(w && h)) return;
    const worldWidth = Math.max(this.specimen.frameWidth, (this.specimen.frameHeight * w) / h);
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

  update(state) {
    this.center.value = state.position / 100;
    // On a folded frog, an abdominal window should leave the splayed feet intact.
    this.lateralLimit.value = state.reveal === "organs" ? (this.specimen.organWindowRadius ?? 100) : 100;
    this.halfWidth.value = state.width / 200;
    for (const [id, flag] of this.cutFlags) {
      flag.value = Number(
        !state.isolated &&
          state.mode === "cutaway" &&
          exposed[state.reveal].includes(id),
      );
    }
    const visibleLayers = new Set();
    this.visibleMeshes = [];
    this.visibleParts.clear();
    for (const { mesh, layer, part, material, baseOpacity } of this.meshes) {
      const l = state.layers[layer],
        p = state.parts[part];
      const opacity = baseOpacity * (state.isolated ? 1 : l.opacity * p.opacity);
      mesh.visible = state.isolated
        ? part === state.isolated
        : l.visible && p.visible && opacity > 0.001;
      if (mesh.visible) {
        visibleLayers.add(layer);
        this.visibleMeshes.push(mesh);
        this.visibleParts.add(mesh.userData.partId);
      }
      const blended = opacity < 0.999;
      if (material.transparent !== blended) {
        material.transparent = blended;
        material.depthWrite = !blended;
        material.needsUpdate = true;
      }
      material.opacity = opacity;
      mesh.castShadow = !blended;
      mesh.renderOrder = blended ? 6 - layerOrder.indexOf(layer) : 0;
    }
    this.topLayer = layerOrder.find((layer) => visibleLayers.has(layer));
    this.dirty = true;
  }

  // Draw the specimen as `state` describes it and return the canvas, ready to be copied.
  // The camera holds still while `frozen` is set, so a copy keeps matching the live view.
  capture(state) {
    this.update(state);
    this.renderer.render(this.scene, this.camera);
    return this.renderer.domElement;
  }

  pickPart(clientX, clientY) {
    const { left, top, width, height } = this.stage.getBoundingClientRect();
    if (
      !width ||
      !height ||
      clientX < left ||
      clientX >= left + width ||
      clientY < top ||
      clientY >= top + height
    )
      return null;
    this.camera.updateMatrixWorld();
    this.raycaster.setFromCamera(
      {
        x: (2 * (clientX - left)) / width - 1,
        y: 1 - (2 * (clientY - top)) / height,
      },
      this.camera,
    );
    const [hit] = this.raycaster.intersectObjects(this.visibleMeshes, false);
    if (!hit) return null;
    const { object, face, barycoord, point } = hit;
    const sections = object.geometry.getAttribute("_section");
    return {
      part: object.userData.partId,
      material: object.material.name,
      section:
        sections.getX(face.a) * barycoord.x +
        sections.getX(face.b) * barycoord.y +
        sections.getX(face.c) * barycoord.z,
      point,
    };
  }

  projectPoint(point) {
    const clip = point.clone().project(this.camera);
    if (Math.abs(clip.x) > 1 || Math.abs(clip.y) > 1 || Math.abs(clip.z) > 1)
      return null;
    return {
      x: ((clip.x + 1) * this.stage.clientWidth) / 2,
      y: ((1 - clip.y) * this.stage.clientHeight) / 2,
    };
  }

  zoomBy(factor) {
    this.camera.zoom = THREE.MathUtils.clamp(
      this.camera.zoom * factor,
      0.35,
      160,
    );
    this.camera.updateProjectionMatrix();
    this.dirty = true;
  }
  action(mode) {
    this.controls.mouseButtons.LEFT =
      mode === "pan" ? THREE.MOUSE.PAN : THREE.MOUSE.ROTATE;
    this.controls.touches.ONE =
      mode === "pan" ? THREE.TOUCH.PAN : THREE.TOUCH.ROTATE;
  }
  fit() {
    this.controls.reset();
    this.camera.position.copy(this.startTarget).add(this.startOffset);
    this.controls.target.copy(this.startTarget);
    this.camera.zoom = 1;
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.dirty = true;
  }
  focus(part) {
    const box = this.bounds.get(part);
    if (!box) return;
    if (!this.restoring)
      this.restoring = {
        target: this.controls.target.clone(),
        position: this.camera.position.clone(),
        zoom: this.camera.zoom,
      };
    this.frameBox(box);
  }
  frameOpening(position, width) {
    const lo = (position - width / 2) / 100,
      hi = (position + width / 2) / 100;
    const box = new THREE.Box3(),
      point = new THREE.Vector3();
    for (const { mesh, part } of this.meshes) {
      if (!this.specimen.sectionParts.includes(part))
        continue;
      const s = mesh.geometry.getAttribute("_section"),
        v = mesh.geometry.getAttribute("position");
      for (let i = 0; i < s.count; i++) {
        const t = s.getX(i);
        if (t >= lo && t <= hi)
          box.expandByPoint(
            point.fromBufferAttribute(v, i).applyMatrix4(mesh.matrixWorld),
          );
      }
    }
    if (!box.isEmpty()) this.frameBox(box);
  }
  frameBox(box) {
    const center = box.getCenter(new THREE.Vector3()),
      size = box.getSize(new THREE.Vector3());
    const direction = this.camera.position
      .clone()
      .sub(this.controls.target)
      .normalize();
    this.controls.target.copy(center);
    this.camera.position.copy(center).addScaledVector(direction, 12);
    // Frame all eight projected corners for a true fit at the current orbit angle.
    this.camera.lookAt(center);
    this.camera.updateMatrixWorld();
    const right = new THREE.Vector3().setFromMatrixColumn(
      this.camera.matrixWorld,
      0,
    );
    const up = new THREE.Vector3().setFromMatrixColumn(
      this.camera.matrixWorld,
      1,
    );
    const extent = (v) =>
      Math.abs(v.x) * size.x + Math.abs(v.y) * size.y + Math.abs(v.z) * size.z;
    this.camera.zoom = Math.min(
      140,
      (0.73 * (this.camera.right - this.camera.left)) /
        Math.max(0.02, extent(right)),
      (0.65 * (this.camera.top - this.camera.bottom)) /
        Math.max(0.02, extent(up)),
    );
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.dirty = true;
  }
  unfocus() {
    if (!this.restoring) return;
    const { target, position, zoom } = this.restoring;
    this.restoring = null;
    this.controls.target.copy(target);
    this.camera.position.copy(position);
    this.camera.zoom = zoom;
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.dirty = true;
  }
  updateAxes() {
    const paths = document.querySelectorAll(".axis path"),
      texts = document.querySelectorAll(".axis text");
    const rot = this.camera.quaternion.clone().invert();
    [
      new THREE.Vector3(1, 0, 0),
      new THREE.Vector3(0, 0, 1),
      new THREE.Vector3(0, 1, 0),
    ].forEach((axis, i) => {
      const v = axis.applyQuaternion(rot),
        x = 25 + 19 * v.x,
        y = 29 - 19 * v.y;
      paths[i].setAttribute("d", "M25 29L" + x + " " + y);
      texts[i].setAttribute("x", 25 + 25 * v.x - 2);
      texts[i].setAttribute("y", 29 - 25 * v.y + 2);
    });
  }
}
