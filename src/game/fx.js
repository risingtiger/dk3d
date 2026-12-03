import { renderWGSL, computeWGSL } from "./fx-shaders.js";

const MAX_PARTICLES = 8192;
const PARTICLE_FLOATS = 16;
const GLOBALS_BYTES = 48;
const HOLD_FRAMES = 3;

const PALETTE = [
  [1.0, 0.82, 0.25], // gold
  [0.35, 0.75, 1.0], // sky blue
  [1.0, 0.45, 0.7], // pink
  [0.5, 1.0, 0.55], // green
  [1.0, 1.0, 1.0], // white
  [0.75, 0.5, 1.0], // purple
];

const rand = (a, b) => a + Math.random() * (b - a);
const pick = (arr) => arr[(Math.random() * arr.length) | 0];

/**
 * A transparent WebGPU canvas over the 3D stage. It draws the celebration particles and the
 * orb transition between two snapshots of the stage. It only runs frames while something moves.
 * Without WebGPU every method does nothing and `ready` stays false.
 */
export class Fx {
  constructor(canvas) {
    this.canvas = canvas;
    this.ready = false;
    this.tr = null;
    this.sim = 0; // seconds of particle motion left to simulate
    this.raf = 0;
    this.particleCursor = 0;
    this.celebration = 0;
    this.startTime = performance.now();
    this.lastTime = this.startTime;
    this.init().catch((error) => console.warn("Effects are off", error));
  }

  async init() {
    if (!navigator.gpu) return;
    const adapter = await navigator.gpu.requestAdapter({
      powerPreference: "high-performance",
    });
    if (!adapter) return;
    const device = await adapter.requestDevice();
    this.device = device;
    this.context = this.canvas.getContext("webgpu");
    this.format = navigator.gpu.getPreferredCanvasFormat();
    this.context.configure({
      device,
      format: this.format,
      alphaMode: "premultiplied",
    });
    this.createResources();
    this.resize();
    new ResizeObserver(() => {
      this.resize();
      this.wake();
    }).observe(this.canvas);
    device.lost.then(() => {
      this.ready = false;
      this.finish();
    });
    this.ready = true;
  }

  createResources() {
    const { device, format } = this;
    this.globals = device.createBuffer({
      size: GLOBALS_BYTES,
      usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
    });
    this.globalsData = new Float32Array(GLOBALS_BYTES / 4);
    this.particles = device.createBuffer({
      size: MAX_PARTICLES * PARTICLE_FLOATS * 4,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });
    this.sampler = device.createSampler({
      magFilter: "linear",
      minFilter: "linear",
    });
    this.blank = device.createTexture({
      size: [1, 1],
      format: "rgba8unorm",
      usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST,
    });

    const V = GPUShaderStage.VERTEX,
      F = GPUShaderStage.FRAGMENT,
      C = GPUShaderStage.COMPUTE;
    this.renderLayout = device.createBindGroupLayout({
      entries: [
        { binding: 0, visibility: V | F, buffer: { type: "uniform" } },
        { binding: 1, visibility: F, sampler: {} },
        { binding: 2, visibility: F, texture: {} },
        { binding: 3, visibility: F, texture: {} },
        { binding: 4, visibility: V, buffer: { type: "read-only-storage" } },
      ],
    });
    const computeLayout = device.createBindGroupLayout({
      entries: [
        { binding: 0, visibility: C, buffer: { type: "uniform" } },
        { binding: 1, visibility: C, buffer: { type: "storage" } },
      ],
    });
    const renderModule = device.createShaderModule({ code: renderWGSL });
    const computeModule = device.createShaderModule({ code: computeWGSL });
    const layout = device.createPipelineLayout({
      bindGroupLayouts: [this.renderLayout],
    });
    // Everything is premultiplied alpha.
    const over = {
      color: { srcFactor: "one", dstFactor: "one-minus-src-alpha" },
      alpha: { srcFactor: "one", dstFactor: "one-minus-src-alpha" },
    };
    const light = { color: { srcFactor: "one", dstFactor: "one" }, alpha: over.alpha };
    const pipeline = (vs, fs, blend) =>
      device.createRenderPipeline({
        layout,
        vertex: { module: renderModule, entryPoint: vs },
        fragment: {
          module: renderModule,
          entryPoint: fs,
          targets: [{ format, blend }],
        },
        primitive: { topology: "triangle-list" },
      });
    this.tilePipeline = pipeline("vs_tile", "fs_image", over);
    this.glowPipeline = pipeline("vs_glow", "fs_glow", light);
    this.paperPipeline = pipeline("vs_paper", "fs_paper", over);
    this.computePipeline = device.createComputePipeline({
      layout: device.createPipelineLayout({ bindGroupLayouts: [computeLayout] }),
      compute: { module: computeModule, entryPoint: "cs_particles" },
    });
    this.computeBindGroup = device.createBindGroup({
      layout: computeLayout,
      entries: [
        { binding: 0, resource: { buffer: this.globals } },
        { binding: 1, resource: { buffer: this.particles } },
      ],
    });
    this.idleBindGroup = this.bindGroup(this.blank, this.blank);
  }

  bindGroup(a, b) {
    return this.device.createBindGroup({
      layout: this.renderLayout,
      entries: [
        { binding: 0, resource: { buffer: this.globals } },
        { binding: 1, resource: this.sampler },
        { binding: 2, resource: a.createView() },
        { binding: 3, resource: b.createView() },
        { binding: 4, resource: { buffer: this.particles } },
      ],
    });
  }

  resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2.5);
    const w = Math.max(1, Math.round(this.canvas.clientWidth * dpr));
    const h = Math.max(1, Math.round(this.canvas.clientHeight * dpr));
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }
  }

  // ---------- Transition ----------

  /** Copy what a canvas shows right now into a texture. Call it straight after rendering. */
  snapshot(source) {
    const size = [source.width, source.height];
    const texture = this.device.createTexture({
      size,
      format: "rgba8unorm",
      usage:
        GPUTextureUsage.TEXTURE_BINDING |
        GPUTextureUsage.COPY_DST |
        GPUTextureUsage.RENDER_ATTACHMENT,
    });
    this.device.queue.copyExternalImageToTexture(
      { source },
      { texture, premultipliedAlpha: true },
      size,
    );
    return texture;
  }

  /** Scramble `from` into little orbs and settle them back as `to`. Resolves when it is done. */
  transition(from, to, seconds, rows) {
    this.finish();
    const cols = Math.round(rows * (to.width / to.height));
    return new Promise((resolve) => {
      const tr = {
        from,
        to,
        cols,
        rows,
        resolve,
        start: performance.now(),
        duration: seconds * 1000,
        bindGroup: this.bindGroup(from, to),
        hold: HOLD_FRAMES,
      };
      // Frames stop while the page is hidden, and the game should still move on.
      tr.timer = setTimeout(() => {
        if (this.tr === tr) this.finish();
      }, tr.duration + 600);
      this.tr = tr;
      this.wake();
    });
  }

  /** End the transition now. */
  finish() {
    const tr = this.tr;
    if (!tr) return;
    this.tr = null;
    clearTimeout(tr.timer);
    tr.from.destroy();
    tr.to.destroy();
    tr.resolve();
    this.wake();
  }

  // ---------- Particles ----------

  spawn(list) {
    if (!this.ready) return;
    const data = new Float32Array(list.length * PARTICLE_FLOATS);
    let longest = 0;
    list.forEach((p, i) => {
      const c = p.color || pick(PALETTE);
      longest = Math.max(longest, p.life);
      data.set(
        [
          p.x,
          p.y,
          p.vx || 0,
          p.vy || 0,
          c[0],
          c[1],
          c[2],
          p.alpha ?? 1,
          p.life,
          p.life,
          p.size,
          p.kind || 0,
          p.spin || 0,
          p.drag ?? 2,
          p.gravity ?? 0,
          Math.random(),
        ],
        i * PARTICLE_FLOATS,
      );
    });
    // Ring buffer: write in up to two pieces when wrapping around.
    let offset = 0;
    while (offset < list.length) {
      const n = Math.min(
        list.length - offset,
        MAX_PARTICLES - this.particleCursor,
      );
      this.device.queue.writeBuffer(
        this.particles,
        this.particleCursor * PARTICLE_FLOATS * 4,
        data,
        offset * PARTICLE_FLOATS,
        n * PARTICLE_FLOATS,
      );
      offset += n;
      this.particleCursor = (this.particleCursor + n) % MAX_PARTICLES;
    }
    this.sim = Math.max(this.sim, longest + 0.1);
    this.wake();
  }

  get unit() {
    return Math.max(0.6, this.canvas.clientWidth / 1200);
  }

  /** Sparkly burst for a correctly placed word. */
  burst(x, y, { count = 90, power = 1 } = {}) {
    const u = this.unit;
    const list = [];
    for (let i = 0; i < count; i++) {
      const a = Math.random() * Math.PI * 2;
      const s = rand(80, 520) * power * u;
      const star = Math.random() < 0.35;
      list.push({
        x,
        y,
        vx: Math.cos(a) * s,
        vy: Math.sin(a) * s,
        life: rand(0.7, 1.6),
        size: rand(5, 13) * u * (star ? 2.2 : 1),
        kind: star ? 1 : 0,
        spin: rand(-3, 3),
        drag: 2.2,
        gravity: 260 * u,
      });
    }
    list.push({ x, y, life: 0.9, size: 150 * u * power, kind: 2, color: [1, 0.9, 0.5] });
    list.push({ x, y, life: 1.2, size: 230 * u * power, kind: 2, color: [0.5, 0.8, 1], alpha: 0.7 });
    list.push({ x, y, life: 0.6, size: 60 * u, kind: 0, color: [1, 1, 0.9], alpha: 1.4, drag: 0 });
    this.spawn(list);
  }

  /** A few twinkles around a point (used under placed words). */
  twinkle(x, y, radius = 40) {
    const u = this.unit;
    const list = [];
    for (let i = 0; i < 14; i++) {
      list.push({
        x: x + rand(-radius, radius) * u,
        y: y + rand(-radius, radius) * 0.6 * u,
        vy: rand(-40, -10) * u,
        life: rand(0.6, 1.2),
        size: rand(10, 20) * u,
        kind: 1,
        spin: rand(-2, 2),
        color: pick([
          [1, 0.9, 0.4],
          [1, 1, 1],
          [0.6, 0.85, 1],
        ]),
      });
    }
    this.spawn(list);
  }

  firework(x, y) {
    const u = this.unit;
    const color = pick(PALETTE);
    const list = [];
    const n = 140;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 + rand(-0.05, 0.05);
      const s = rand(260, 420) * u;
      list.push({
        x,
        y,
        vx: Math.cos(a) * s,
        vy: Math.sin(a) * s,
        life: rand(1.2, 2.0),
        size: rand(6, 10) * u,
        kind: 0,
        color: Math.random() < 0.2 ? [1, 1, 1] : color,
        drag: 1.6,
        gravity: 140 * u,
      });
    }
    list.push({ x, y, life: 1.0, size: 260 * u, kind: 2, color, alpha: 0.8 });
    this.spawn(list);
  }

  confetti(count = 500) {
    const u = this.unit;
    const W = this.canvas.clientWidth;
    const list = [];
    for (let i = 0; i < count; i++) {
      list.push({
        x: rand(0, W),
        y: rand(-300, -10),
        vx: rand(-60, 60),
        vy: rand(120, 260),
        life: rand(3, 4.5),
        size: rand(7, 12) * u,
        kind: 3,
        spin: rand(-6, 6),
        drag: 0.6,
        gravity: 90,
      });
    }
    this.spawn(list);
  }

  /** Big celebration for finishing a whole layer. */
  grandCelebration() {
    const W = this.canvas.clientWidth,
      H = this.canvas.clientHeight;
    const celebration = this.celebration;
    this.confetti();
    for (let i = 0; i < 9; i++) {
      setTimeout(
        () => {
          if (celebration === this.celebration)
            this.firework(rand(0.15, 0.85) * W, rand(0.12, 0.55) * H);
        },
        i * 280 + rand(0, 150),
      );
    }
  }

  /** Remove every particle and any transition, for leaving the game. */
  clear() {
    this.celebration++;
    this.finish();
    if (!this.ready) return;
    this.device.queue.writeBuffer(
      this.particles,
      0,
      new Float32Array(MAX_PARTICLES * PARTICLE_FLOATS),
    );
    this.sim = 0;
    this.wake();
  }

  // ---------- Frame loop ----------

  wake() {
    if (!this.ready || this.raf) return;
    this.lastTime = performance.now();
    this.raf = requestAnimationFrame((t) => this.frame(t));
  }

  frame(now) {
    this.raf = 0;
    if (!this.ready) return;
    const dt = Math.min(0.05, Math.max(0, (now - this.lastTime) / 1000));
    this.lastTime = now;

    let progress = 0;
    if (this.tr) {
      const tr = this.tr;
      progress = Math.min(1, (now - tr.start) / tr.duration);
      if (progress >= 1) {
        if (!tr.done) {
          tr.done = true;
          tr.resolve();
        }
        // The finished picture stays for a few frames while the live view takes over.
        if (tr.hold-- <= 0) this.finish();
      }
    }
    const tr = this.tr;
    const w = this.canvas.clientWidth,
      h = this.canvas.clientHeight;
    const g = this.globalsData;
    g[0] = w;
    g[1] = h;
    g[2] = (now - this.startTime) / 1000;
    g[3] = progress;
    g[4] = 0;
    g[5] = 0;
    g[6] = w;
    g[7] = h;
    g[8] = tr ? tr.cols : 1;
    g[9] = tr ? tr.rows : 1;
    g[10] = dt;
    this.device.queue.writeBuffer(this.globals, 0, g);

    const encoder = this.device.createCommandEncoder();
    const cpass = encoder.beginComputePass();
    cpass.setPipeline(this.computePipeline);
    cpass.setBindGroup(0, this.computeBindGroup);
    cpass.dispatchWorkgroups(Math.ceil(MAX_PARTICLES / 64));
    cpass.end();

    const pass = encoder.beginRenderPass({
      colorAttachments: [
        {
          view: this.context.getCurrentTexture().createView(),
          clearValue: { r: 0, g: 0, b: 0, a: 0 },
          loadOp: "clear",
          storeOp: "store",
        },
      ],
    });
    pass.setBindGroup(0, tr ? tr.bindGroup : this.idleBindGroup);
    if (tr) {
      pass.setPipeline(this.tilePipeline);
      pass.draw(6, tr.cols * tr.rows);
    }
    pass.setPipeline(this.glowPipeline);
    pass.draw(6, MAX_PARTICLES);
    pass.setPipeline(this.paperPipeline);
    pass.draw(6, MAX_PARTICLES);
    pass.end();
    this.device.queue.submit([encoder.finish()]);

    this.sim = Math.max(0, this.sim - dt);
    if ((this.tr || this.sim > 0) && !this.raf)
      this.raf = requestAnimationFrame((t) => this.frame(t));
  }
}
