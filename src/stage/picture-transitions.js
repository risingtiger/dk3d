import { drawCanvasTrails, cutLine, revealLight } from "./picture-vfx.js";

const HATCH_MS = 3450;
const DEPART_MS = 2000;
const HIGHLIGHT_MS = DEPART_MS + 525; // Keep the location visible through the start of the flight.
const CAMERA_MS = 1530;
const ARRIVAL_MS = 1180;
const ZOOM_MS = DEPART_MS + CAMERA_MS + ARRIVAL_MS;

// All rectangles use CSS pixels, except for the source rectangles written in the lesson profile.
const mix = (a, b, t) => a + (b - a) * t;
const ease = (t, start, end) => {
  const n = Math.max(0, Math.min(1, (t - start) / (end - start)));
  return n * n * (3 - 2 * n);
};
const blendRect = (a, b, t) => a.map((value, i) => mix(value, b[i], t));

function onScreen([x, y, w, h], frame, image) {
  return [frame[0] + x * frame[2] / image.width, frame[1] + y * frame[3] / image.height,
    w * frame[2] / image.width, h * frame[3] / image.height];
}

function labelFocus(ctx, [x, y, w, h], width, height, name, strength) {
  if (!strength) return;
  ctx.save();
  ctx.globalAlpha = strength;
  const cy = y + h / 2;
  ctx.font = 'bold 16px "DM Sans", sans-serif';
  const tagWidth = ctx.measureText(name).width + 24;
  const tagX = Math.max(5, Math.min(width - tagWidth - 5, x + w / 2 - tagWidth / 2));
  const rim = h * 1.3 + 8;
  const tagY = cy - rim >= 42 ? cy - rim - 37 : Math.min(height - 35, cy + rim + 7);
  ctx.fillStyle = "#ffe4a1";
  ctx.beginPath();
  ctx.roundRect(tagX, tagY, tagWidth, 30, 10);
  ctx.fill();
  ctx.fillStyle = "#263428";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(name, tagX + tagWidth / 2, tagY + 15);
  ctx.restore();
}

// Both the first glimpse and the full arrival use the same crop of the destination artwork.
function roomImageFrame(art, [x, y, w, h]) {
  const scale = Math.max(w / art.width, h / art.height);
  const imageWidth = art.width * scale, imageHeight = art.height * scale;
  return [x + (w - imageWidth) / 2, y + (h - imageHeight) / 2, imageWidth, imageHeight];
}

function drawRoom(ctx, art, [x, y, w, h], opacity, radius) {
  if (opacity <= 0) return;
  ctx.save();
  ctx.globalAlpha = opacity;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, radius);
  ctx.clip();
  ctx.drawImage(art, ...roomImageFrame(art, [x, y, w, h]));
  ctx.restore();
}

// Follow the projected opening until the interior appears, then carry the orbit
// across the room in picture coordinates. Sampling this on the camera timeline
// makes a mid-flight reversal pick up the very same trails.
function trailFrame(window, room, roomRect, ms, enter) {
  const [x, y, w, h] = window;
  const gather = ease(ms, 0, DEPART_MS);
  const span = w * mix(4.8, 2.35, gather), rise = h * mix(7.4, 3.65, gather);
  const outside = [x + (w - span) / 2, y + (h - rise) / 2, span, rise];
  if (!enter) return outside;
  const art = room.art;
  const center = [art.width / 2, art.height / 2];
  const { from, to } = room.view.arrivalFocus ?? { from: center, to: center };
  const sweep = ease(ms, DEPART_MS + CAMERA_MS * .55, ZOOM_MS);
  const cx = mix(from[0], to[0], sweep) - Math.sin(sweep * Math.PI) * art.width * .085;
  const cy = mix(from[1], to[1], sweep);
  const rw = art.width * mix(.38, .57, sweep), rh = art.height * mix(.40, .32, sweep);
  const inside = onScreen([cx - rw / 2, cy - rh / 2, rw, rh], roomImageFrame(art, roomRect), art);
  return blendRect(outside, inside, enter);
}

function drawZoom(ctx, overview, room, t, width, height, zoomFocus) {
  const ms = t * ZOOM_MS;
  const flight = Math.max(0, (ms - DEPART_MS) / CAMERA_MS);
  const highlightPhase = Math.min(1, ms / HIGHLIGHT_MS);
  const view = room.view;
  const { x, y, width: w = 140, height: h = 90 } = view.focus;
  const opening = [x - w / 2, y - h / 2, w, h];
  const original = onScreen(opening, overview.frame, overview.art);
  const clipped = original[0] < 0 || original[1] < 0 ||
    original[0] + original[2] > width || original[1] + original[3] > height;
  const fit = Math.min(width / overview.art.width, height / overview.art.height) / 1.02;
  const fitWidth = overview.art.width * fit, fitHeight = overview.art.height * fit;
  const whole = [(width - fitWidth) / 2, (height - fitHeight) / 2, fitWidth, fitHeight];
  // Even after a child has panned the stern off screen, first show where the cabin is.
  const orientation = clipped
    ? blendRect(overview.frame, whole, ease(ms, 0, 450))
    : overview.frame;
  const scale = Math.min(.78 * width / w, .78 * height / h);
  const close = [width / 2 - x * scale, height / 2 - y * scale,
    overview.art.width * scale, overview.art.height * scale];
  // A gentle push starts as the locator lights up. Keep the destination in view even at the edge.
  const push = .09 * ease(ms, 80, 750) + .07 * ease(ms, 750, DEPART_MS);
  const [ox, oy, ow, oh] = orientation;
  const fx = ox + x * ow / overview.art.width, fy = oy + y * oh / overview.art.height;
  const approach = [ox + push * (ox - fx + (width / 2 - fx) / 2),
    oy + push * (oy - fy + (height / 2 - fy) / 2), ow * (1 + push), oh * (1 + push)];
  const frame = blendRect(approach, close, ease(flight, 0, .89));
  const window = onScreen(opening, frame, overview.art);
  const enter = ease(flight, .32, 1);
  ctx.globalAlpha = 1 - enter;
  ctx.drawImage(overview.art, ...frame);
  ctx.globalAlpha = 1;
  // The close-up appears behind the glass before the opening grows to fill the screen.
  const arrival = ease(flight, .29, .55);
  const roomRect = blendRect(window, room.frame, enter);
  const light = .52 + .10 * Math.sin(highlightPhase * Math.PI * 3);
  drawRoom(ctx, room.art, window, ease(ms, 90, 820) * light * (1 - arrival), 6);
  labelFocus(ctx, window, width, height, view.name,
    ease(ms, 0, clipped ? 490 : 230) * (1 - ease(ms, DEPART_MS, HIGHLIGHT_MS)));
  // Paint the new illustration inside the actual windows, then grow it to the stage.
  if (enter > 0) {
    drawRoom(ctx, room.art, roomRect, arrival, 6 * (1 - enter));
  }
  const opacity = ease(t, 0, .09) * (1 - ease(t, .85, 1));
  const rect = trailFrame(window, room, roomRect, ms, enter);
  if (zoomFocus) zoomFocus.draw(rect, t, opacity);
  else drawCanvasTrails(ctx, rect, t, opacity);
}

function drawHatch(ctx, base, open, t) {
  const rect = open.view.rect;
  const [x, y, w, h] = onScreen(rect, open.frame, open.art);
  const lift = ease(t, .23, .96);
  ctx.drawImage(open.art, ...open.frame);
  ctx.save();
  ctx.beginPath();
  ctx.rect(x, y, w, h);
  ctx.clip();
  const remaining = 1 - lift;
  const edge = y + h * remaining;
  if (remaining > 0) {
    // Retract the planks under the top lip. The waterline stays at the bottom of the ship.
    const slide = rect[3] * lift * .30;
    ctx.drawImage(base, rect[0], rect[1] + slide, rect[2], rect[3] * remaining,
      x, y, w, h * remaining);
  }
  if (lift > 0 && lift < 1) {
    revealLight(ctx, x, edge, w, y + h, lift);
    const depth = Math.max(3, h * .12);
    const shade = ctx.createLinearGradient(0, edge, 0, edge + depth);
    shade.addColorStop(0, "rgba(35,16,5,.62)");
    shade.addColorStop(1, "transparent");
    ctx.fillStyle = shade;
    ctx.fillRect(x, edge, w, depth);
    ctx.fillStyle = "#e3b16c";
    ctx.fillRect(x, edge - 1.5, w, 1.5);
  }
  ctx.restore();
  cutLine(ctx, [x, y, w, h], t, lift, open.view.material === "wood");
}

/** Paint only while traveling. The live scene already holds the requested destination. */
export function animatePictureChange(stage, from, to, interrupted, onCue) {
  const zoom = from.view?.kind === "zoom" || to.view?.kind === "zoom";
  const entering = zoom ? to.view?.kind === "zoom" : Boolean(to.view);
  const swapHatches = !zoom && from.view && to.view;
  const duration = zoom ? ZOOM_MS : HATCH_MS;
  const frame = document.createElement("canvas");
  frame.className = "travel-frame";
  frame.setAttribute("aria-hidden", "true");
  frame.width = stage.canvas.width;
  frame.height = stage.canvas.height;
  const ctx = frame.getContext("2d", { alpha: false });
  const { clientWidth: width, clientHeight: height } = stage.element;
  if (!ctx || !width || !height) return;
  ctx.scale(frame.width / width, frame.height / height);
  stage.element.append(frame);
  const length = swapHatches ? duration * 2 : duration;
  // A second tap can turn the hatch or the camera around at the frame the child just saw.
  const reversing = interrupted && interrupted.from === to.view && interrupted.to === from.view;
  let progress = reversing ? 1 - interrupted.progress : 0;
  const play = (cue, fraction) => {
    // Keep the cue with the physical movement, including a reversal partway through it.
    const cueStart = { cutawayOpen: .72, cutawayClose: 2.12, zoomIn: .08, zoomOut: 0 };
    const elapsed = fraction * duration / 1000 - cueStart[cue];
    onCue(cue, Math.max(0, elapsed), Math.max(0, -elapsed));
  };
  return new Promise((resolve) => {
    let raf, switched = false;
    const finish = () => {
      cancelAnimationFrame(raf);
      stage.zoomFocus?.hide();
      frame.remove();
      if (stage.cancelTravel === finish) stage.cancelTravel = null;
      resolve();
      return { from: from.view, to: to.view, progress };
    };
    stage.cancelTravel = finish;
    switched = Boolean(swapHatches && progress >= .5);
    const cue = zoom ? (entering ? "zoomIn" : "zoomOut")
      : (from.view && !switched ? "cutawayClose" : "cutawayOpen");
    play(cue, swapHatches ? (2 * progress) % 1 : progress);
    const started = performance.now() - progress * length;
    const draw = (now) => {
      const t = Math.max(0, Math.min(1, (now - started) / length));
      progress = t;
      ctx.fillStyle = "black";
      ctx.fillRect(0, 0, width, height);
      if (zoom) {
        drawZoom(ctx, entering ? from : to, entering ? to : from, entering ? t : 1 - t, width, height, stage.zoomFocus);
      } else if (swapHatches) {
        if (t >= .5 && !switched) { switched = true; play("cutawayOpen", 0); }
        drawHatch(ctx, from.base, t < .5 ? from : to, Math.abs(2 * t - 1));
      } else {
        drawHatch(ctx, entering ? from.art : to.art, entering ? to : from, entering ? t : 1 - t);
      }
      if (t < 1) raf = requestAnimationFrame(draw);
      else finish();
    };
    draw(performance.now());
  });
}
