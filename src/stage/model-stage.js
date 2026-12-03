import * as THREE from "three/webgpu";
import { attribute, color, frontFacing, materialColor, uniform } from "three/tsl";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { Stage } from "./stage.js";
import { addStudioLights, makeStudioEnvironment } from "./studio.js";

// A little room around thin parts helps with touch. A direct hit always wins.
const nearbyOffsets = [[-1, 0], [1, 0], [0, -1], [0, 1]];

/**
 * A layered 3D specimen from a glTF file. Every mesh carries its stable part ID and a `_section`
 * attribute: x runs from head (0) to tail (1), and y and z shape the cutaway window.
 */
export class ModelStage extends Stage {
  static features = { orbit: true, parts: true, cutaway: true };

  constructor(element, specimen, callbacks) {
    super(element, specimen, callbacks, {
      target: specimen.target,
      offset: specimen.viewOffset,
      frameWidth: specimen.frameWidth,
      frameHeight: specimen.frameHeight,
    });
    this.layerIds = specimen.layers.map((layer) => layer.id);
    this.meshes = [];
    this.bounds = new Map();
    this.visibleMeshes = [];
    this.visibleParts = new Set();
    this.raycaster = new THREE.Raycaster();
    this.center = uniform(0.25);
    this.halfWidth = uniform(0.07);
    this.lateralLimit = uniform(100);
    this.cutFlags = new Map();
    this.restoring = null;
  }

  get loadingLabel() {
    return "Loading model";
  }

  get description() {
    return "Rotate, pan, and zoom the three-dimensional " + this.specimen.name.toLowerCase();
  }

  async populate(progress) {
    const { renderer, scene, specimen } = this;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    scene.environment = makeStudioEnvironment();
    scene.environmentIntensity = 0.64;
    addStudioLights(scene);

    const gltf = await new GLTFLoader().loadAsync(specimen.model, (event) => {
      if (event.lengthComputable) progress(event.loaded / event.total);
    });
    const root = gltf.scene.children.find((o) => o.userData.id === specimen.id);
    if (!root?.userData.metersPerModelUnit) throw Error("Missing specimen scale");
    gltf.scene.scale.setScalar(1 / root.userData.metersPerModelUnit);
    scene.add(gltf.scene);
    gltf.scene.updateMatrixWorld(true);
    gltf.scene.traverse((mesh) => {
      if (mesh.isMesh) this.addMesh(mesh);
    });
  }

  addMesh(mesh) {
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
      roughnessMap: src.roughnessMap,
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
    const section = attribute("_section", "vec3");
    const openingSurface = section.y.greaterThan(-0.74).and(section.z.lessThan(this.lateralLimit));
    const cut = section.x.sub(this.center).abs().lessThan(this.halfWidth).and(openingSurface);
    m.maskNode = flag.lessThan(0.5).or(cut.not());
    if (layer === "skin") {
      const innerSurface = frontFacing.select(materialColor, color(0xe3ceb1));
      const cutEdge = section.x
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
  }

  update(state) {
    this.center.value = state.position / 100;
    // On a folded frog, an abdominal window should leave the splayed feet intact.
    this.lateralLimit.value =
      state.reveal === "organs" ? (this.specimen.organWindowRadius ?? 100) : 100;
    this.halfWidth.value = state.width / 200;
    for (const [id, flag] of this.cutFlags) {
      flag.value = Number(
        !state.isolated && state.mode === "cutaway" &&
          (state.reveal === "muscles" ? id === "skin" : id !== state.reveal),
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
      // Faded outer layers draw after the layers they cover.
      mesh.renderOrder = blended ? this.layerIds.length + 1 - this.layerIds.indexOf(layer) : 0;
    }
    this.topLayer = this.layerIds.find((layer) => visibleLayers.has(layer)) ?? null;
    this.dirty = true;
  }

  // ---------- Picking ----------

  partPath(layer, part) {
    return `${this.specimen.id}.${layer}.${part}`;
  }

  /** The visible part under a client point, with the material, the head-to-tail section and the world point. */
  pickPart(clientX, clientY) {
    const device = this.toDevice(clientX, clientY);
    if (!device) return null;
    this.camera.updateMatrixWorld();
    this.raycaster.setFromCamera(device, this.camera);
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

  /** Like `pickPart`, but tries a few points around a miss. */
  pickNear(x, y, radius) {
    const hit = this.pickPart(x, y);
    if (hit) return hit;
    for (const [dx, dy] of nearbyOffsets) {
      const cx = x + dx * radius;
      const cy = y + dy * radius;
      if (document.elementFromPoint(cx, cy) !== this.canvas) continue;
      const nearby = this.pickPart(cx, cy);
      if (nearby) return nearby;
    }
    return null;
  }

  offers(card, layer) {
    return card.targets.some(({ part }) => this.visibleParts.has(this.partPath(layer, part)));
  }

  match(card, layer, { clientX, clientY, pointerType }) {
    const hit = this.pickNear(clientX, clientY, pointerType === "touch" ? 12 : 5);
    const matched =
      hit &&
      card.targets.some(
        ({ part, material, section }) =>
          hit.part === this.partPath(layer, part) &&
          (!material || hit.material === material) &&
          (!section || (hit.section >= section[0] && hit.section < section[1])),
      );
    return matched ? { part: hit.part, anchors: [hit.point] } : null;
  }

  shows(hit) {
    return this.visibleParts.has(hit.part);
  }

  // ---------- Framing ----------

  /** Frame one part, remembering the view to return to. */
  focus(part) {
    const box = this.bounds.get(part);
    if (!box) return;
    this.restoring ??= {
      target: this.controls.target.clone(),
      position: this.camera.position.clone(),
      zoom: this.camera.zoom,
    };
    this.frameBox(box);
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

  /** Frame the cutaway window, from `position` and `width` in percent of body length. */
  frameOpening(position, width) {
    const lo = (position - width / 2) / 100,
      hi = (position + width / 2) / 100;
    const box = new THREE.Box3(),
      point = new THREE.Vector3();
    for (const { mesh, part } of this.meshes) {
      if (!this.specimen.sectionParts.includes(part)) continue;
      const s = mesh.geometry.getAttribute("_section"),
        v = mesh.geometry.getAttribute("position");
      for (let i = 0; i < s.count; i++) {
        const t = s.getX(i);
        if (t >= lo && t <= hi)
          box.expandByPoint(point.fromBufferAttribute(v, i).applyMatrix4(mesh.matrixWorld));
      }
    }
    if (!box.isEmpty()) this.frameBox(box);
  }

  frameBox(box) {
    const center = box.getCenter(new THREE.Vector3()),
      size = box.getSize(new THREE.Vector3());
    const direction = this.camera.position.clone().sub(this.controls.target).normalize();
    this.controls.target.copy(center);
    this.camera.position.copy(center).addScaledVector(direction, 12);
    // Frame all eight projected corners for a true fit at the current orbit angle.
    this.camera.lookAt(center);
    this.camera.updateMatrixWorld();
    const right = new THREE.Vector3().setFromMatrixColumn(this.camera.matrixWorld, 0);
    const up = new THREE.Vector3().setFromMatrixColumn(this.camera.matrixWorld, 1);
    const extent = (v) =>
      Math.abs(v.x) * size.x + Math.abs(v.y) * size.y + Math.abs(v.z) * size.z;
    this.camera.zoom = Math.min(
      140,
      (0.73 * (this.camera.right - this.camera.left)) / Math.max(0.02, extent(right)),
      (0.65 * (this.camera.top - this.camera.bottom)) / Math.max(0.02, extent(up)),
    );
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.dirty = true;
  }
}
