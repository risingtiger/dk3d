import * as THREE from "three/webgpu";

const lamps = [
  [new THREE.Vector3(-0.55, 0.8, 0.52).normalize(), 18, 2.7, [1, 0.92, 0.79]],
  [new THREE.Vector3(0.34, 0.55, -0.72).normalize(), 24, 3.6, [0.85, 0.95, 1]],
  [new THREE.Vector3(0.82, 0.04, 0.38).normalize(), 48, 1.3, [0.85, 0.9, 1]],
];

/** A floating point studio map that supplies broad reflections on glossy surfaces such as eyes and scales. */
export function makeStudioEnvironment() {
  const w = 256,
    h = 128,
    pixels = new Float32Array(w * h * 4);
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
  const texture = new THREE.DataTexture(pixels, w, h, THREE.RGBAFormat, THREE.FloatType);
  texture.mapping = THREE.EquirectangularReflectionMapping;
  texture.needsUpdate = true;
  return texture;
}

/** Sky, key, rim, and fill lights, with the key light casting the specimen's shadows. */
export function addStudioLights(scene) {
  scene.add(new THREE.HemisphereLight(0xecf5ff, 0xcabda2, 1.15));
  const key = new THREE.DirectionalLight(0xffead0, 2.15);
  key.position.set(-4, 8, 5);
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
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xd9f2ff, 1.73);
  rim.position.set(2, 5, -5);
  scene.add(rim);
  const fill = new THREE.DirectionalLight(0xfff3d9, 0.36);
  fill.position.set(4, 1, 1);
  scene.add(fill);
}
