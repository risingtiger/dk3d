// Deterministic effects run on the picture timeline so reversing a transition retraces the marks.
const TAU = 2 * Math.PI;
const clamp = (n) => Math.max(0, Math.min(1, n));
const grain = (i) => {
  const value = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return value - Math.floor(value);
};

function gleam(ctx, x, y, size) {
  ctx.beginPath();
  ctx.moveTo(x, y - size);
  ctx.lineTo(x + size * .19, y - size * .19);
  ctx.lineTo(x + size * .75, y);
  ctx.lineTo(x + size * .19, y + size * .19);
  ctx.lineTo(x, y + size);
  ctx.lineTo(x - size * .19, y + size * .19);
  ctx.lineTo(x - size * .75, y);
  ctx.lineTo(x - size * .19, y - size * .19);
  ctx.closePath();
  ctx.fill();
}

// Two engraved lines travel from the top midpoint around the corners and meet under the panel.
function rimPoint(t, side, half, h, r) {
  const line = half - r, bend = Math.PI * r / 2, wall = h - 2 * r;
  let d = clamp(t) * (2 * line + 2 * bend + wall);
  if (d <= line) return [side * d, 0];
  d -= line;
  if (d <= bend) return [side * (line + r * Math.sin(d / r)), r * (1 - Math.cos(d / r))];
  d -= bend;
  if (d <= wall) return [side * half, r + d];
  d -= wall;
  if (d <= bend) return [side * (line + r * Math.cos(d / r)), h - r + r * Math.sin(d / r)];
  return [side * Math.max(0, line - (d - bend)), h];
}

export function cutLine(ctx, [x, y, w, h], t, lift, wood) {
  const trace = clamp(t / .32);
  const strength = Math.min(1, t / .055, (1 - t) / .18);
  if (strength <= 0) return;
  const half = w / 2, radius = Math.max(.1, Math.min(h * .20, w * .10));
  ctx.save();
  ctx.translate(x + half, y);
  ctx.globalAlpha = strength;
  ctx.lineWidth = 1.7;
  ctx.lineJoin = "round";
  ctx.strokeStyle = "#ffd48a";
  ctx.shadowColor = "#e6a040";
  ctx.shadowBlur = 7;
  for (const side of [-1, 1]) {
    const steps = Math.ceil(trace * 56);
    ctx.beginPath();
    ctx.moveTo(0, 0);
    for (let i = 1; i <= steps; i++) ctx.lineTo(...rimPoint(i * trace / steps, side, half, h, radius));
    ctx.stroke();
    if (trace < 1) {
      const [sx, sy] = rimPoint(trace, side, half, h, radius);
      ctx.fillStyle = "#fff9d4";
      gleam(ctx, sx, sy, 4 + Math.min(3, h / 24));
    }
  }
  ctx.shadowBlur = 0;
  // Each shaving starts at the traced cut or lifting edge and catches light as it tumbles.
  for (let i = 0; i < 60; i++) {
    const born = .025 + grain(i) * .80;
    const life = (t - born) / (.12 + .08 * grain(i + 61));
    if (life <= 0 || life >= 1) continue;
    const side = i % 2 ? 1 : -1;
    const [sx, sy] = born < .32
      ? rimPoint(born / .32, side, half, h, radius)
      : [w * (grain(i + 125) - .5), h * (1 - lift)];
    const spread = Math.min(48, Math.max(13, h * .65));
    const dx = sx + (grain(i + 2) - .5) * spread * life;
    const dy = sy + spread * (.95 * life * life - .52 * life);
    ctx.save();
    ctx.globalAlpha = strength * Math.sin(life * Math.PI) * .91;
    ctx.translate(dx, dy);
    ctx.rotate(i + side * life * 4);
    ctx.fillStyle = i % 3 ? "#ecca89" : "#fff1c7";
    const length = Math.min(6, Math.max(2, h * .08)) * (.5 + grain(i + 80));
    ctx.beginPath();
    ctx.ellipse(0, 0, wood ? length : 1.5, .9, 0, 0, TAU);
    ctx.fill();
    ctx.restore();
  }
  ctx.restore();
}

/** Moving sunlight across the exposed section, clipped at the traveling edge. */
export function revealLight(ctx, x, edge, w, bottom, lift) {
  const height = bottom - edge;
  if (height < 1) return;
  ctx.save();
  ctx.beginPath();
  ctx.rect(x, edge, w, height);
  ctx.clip();
  const center = x + w * (.05 + .88 * lift);
  const spread = w * .28;
  const light = ctx.createLinearGradient(center - spread, edge, center + spread, bottom);
  light.addColorStop(0, "transparent");
  light.addColorStop(.47, "rgba(255,209,122,.26)");
  light.addColorStop(.54, "rgba(255,234,180,.36)");
  light.addColorStop(.60, "rgba(255,212,127,.16)");
  light.addColorStop(1, "transparent");
  ctx.globalCompositeOperation = "screen";
  ctx.globalAlpha = Math.sin(Math.PI * lift);
  ctx.fillStyle = light;
  ctx.fillRect(x, edge, w, height);
  ctx.restore();
}

// A lightweight version of the traveling lights when the GPU overlay is unavailable.
export function drawCanvasTrails(ctx, [x, y, w, h], phase, opacity) {
  ctx.save();
  ctx.translate(x + w / 2, y + h / 2);
  ctx.globalCompositeOperation = "screen";
  ctx.lineCap = "round";
  for (let i = 0; i < 3; i++) {
    const head = phase * (10.8 + i * .65) + i * TAU / 3;
    const point = (a) => {
      const radius = .52 + i * .048 + .085 * Math.sin(2 * a + i) + .055 * Math.cos(a - phase * 3);
      return [Math.cos(a) * radius * w / 2, Math.sin(a) * radius * h / 2];
    };
    ctx.strokeStyle = i === 1 ? "#7eeade" : "#ffd490";
    ctx.lineWidth = Math.max(1, Math.min(w, h) * .006);
    let last = point(head - 2);
    for (let j = 1; j <= 28; j++) {
      const next = point(head - 2 + 2 * j / 28);
      ctx.globalAlpha = opacity * (j / 28) ** 2;
      ctx.beginPath();
      ctx.moveTo(...last);
      ctx.lineTo(...next);
      ctx.stroke();
      last = next;
    }
    ctx.fillStyle = "#fff4ca";
    gleam(ctx, ...last, Math.max(2, ctx.lineWidth * 2));
  }
  ctx.restore();
}
