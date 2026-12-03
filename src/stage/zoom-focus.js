// Three compiles the same moving ribbons to WGSL on WebGPU and GLSL on WebGL 2.
import { NodeMaterial, QuadMesh, WebGPURenderer } from "three/webgpu";
import { Fn, abs, atan, cos, exp, fract, fwidth, length, max, mix, sin, smoothstep, uniform, uv, vec2, vec3, vec4 } from "three/tsl";

const TAU = Math.PI * 2;
const brass = vec3(1, .60, .19);
const seaGlass = vec3(.12, .85, .78);
const pearl = vec3(1, .95, .76);

// Each arc has two fine filaments, a soft wake, and a bright tip. Sample the radius
// at the fragment's bearing so the wake follows the same curved path as the tip.
function ribbon(p, phase, i) {
  const sweep = phase.mul(10.8 + i * .65).add(i * TAU / 3);
  const angle = atan(p.y, p.x);
  const lag = fract(sweep.sub(angle).div(TAU)).mul(TAU);
  const radiusAt = (a) => sin(a.mul(2).add(i)).mul(.085)
    .add(cos(a.sub(phase.mul(3))).mul(.055)).add(.52 + i * .048);
  const offset = length(p).sub(radiusAt(angle));
  const tail = smoothstep(0, 1.9 + i * .22, lag).oneMinus();
  const width = max(fwidth(offset), .006);
  const filament = (d) => exp(abs(d).div(width).negate());
  const split = sin(lag.mul(2.3)).mul(.058);
  const silk = filament(offset).add(filament(offset.sub(split)).mul(.72));
  const between = offset.sub(split.mul(.5)).div(abs(split).mul(.5).add(width));
  const veil = exp(between.mul(between).negate()).mul(.48);
  const haze = exp(abs(offset).mul(-28)).mul(.42);
  const tint = i === 1 ? seaGlass : brass;
  const light = tint.mul(silk.add(veil).add(haze).mul(tail)).toVar();

  // Glints drift just off the wake, gradually getting smaller and dimmer.
  for (let j = 0; j < 5; j++) {
    const a = sweep.sub(j * .29);
    const drift = sin(phase.mul(13).add(i + j)).mul(j * .014);
    const d = p.sub(vec2(cos(a), sin(a)).mul(radiusAt(a).add(drift)));
    const core = exp(length(d).div(max(width, .019 - j * .002)).negate());
    light.addAssign(mix(tint, pearl, .82).mul(core).mul(3.8 / (1 + j)));
    if (j === 0) {
      const ray = abs(d);
      const glint = exp(ray.x.mul(-40).sub(ray.y.mul(270))).add(exp(ray.y.mul(-35).sub(ray.x.mul(330))));
      light.addAssign(pearl.mul(glint));
    }
  }
  return light;
}

export async function createZoomFocus(stage) {
  const backend = stage.renderer.backend;
  const renderer = new WebGPURenderer({ alpha: true, device: backend.device, forceWebGL: !backend.isWebGPUBackend });
  await renderer.init();
  renderer.setClearColor(0, 0);
  const canvas = renderer.domElement;
  canvas.className = "zoom-light";
  canvas.setAttribute("aria-hidden", "true");
  canvas.hidden = true;
  stage.element.append(canvas);
  const phase = uniform(0);
  const material = new NodeMaterial();
  material.transparent = true;
  material.depthTest = material.depthWrite = false;
  material.fragmentNode = Fn(() => {
    const p = uv().sub(.5).mul(2);
    const energy = ribbon(p, phase, 0).add(ribbon(p, phase, 1)).add(ribbon(p, phase, 2));
    const light = exp(energy.negate()).oneMinus();
    const alpha = max(light.r, max(light.g, light.b));
    return vec4(light.div(max(alpha, .001)), alpha);
  })();
  const quad = new QuadMesh(material);
  return {
    hide() { canvas.hidden = true; },
    draw([x, y, w, h], progress, opacity) {
      // Round the backing size so the camera can move smoothly between reallocations.
      const scale = Math.min(1.6, 1024 / w, 768 / h);
      const bw = Math.max(32, Math.ceil(w * scale / 32) * 32);
      const bh = Math.max(32, Math.ceil(h * scale / 32) * 32);
      if (canvas.width !== bw || canvas.height !== bh) renderer.setSize(bw, bh, false);
      canvas.style.transform = `translate(${x}px,${y}px)`;
      canvas.style.width = w + "px";
      canvas.style.height = h + "px";
      canvas.style.opacity = opacity;
      canvas.hidden = false;
      phase.value = progress;
      quad.render(renderer);
    },
  };
}
