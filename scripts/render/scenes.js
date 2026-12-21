// The models, and one scene per picture. Real product materials, no glowing trims.

const M = {
  rubber: { color: [0.02, 0.02, 0.022], rough: 0.7 },
  aluminium: { color: [0.74, 0.75, 0.76], rough: 0.36, metal: 0.75, finish: 1, grain: 0.1 },
  letter: { color: [0.95, 0.95, 0.94], rough: 0.34, metal: 0.22, finish: 1, grain: 0.05 },
  nickel: { color: [0.6, 0.6, 0.59], rough: 0.24, metal: 1, finish: 1, grain: 0.05 },
  dark: { color: [0.13, 0.135, 0.145], rough: 0.36, metal: 1, finish: 1, grain: 0.05 },
  mesh: { color: [0.62, 0.62, 0.61], rough: 0.3, metal: 1, finish: 2, grain: 0.13 },
  punched: { color: [0.075, 0.078, 0.084], rough: 0.4, metal: 0.5, finish: 3, grain: 0.1 },
  face: { color: [0.17, 0.175, 0.185], rough: 0.42, metal: 0.5 },
  tray: { color: [0.085, 0.088, 0.095], rough: 0.4, metal: 0.3 },
  coat: { color: [0.052, 0.054, 0.058], rough: 0.42 },
  stone: { color: [0.030, 0.031, 0.034], rough: 0.55 },
  plinth: { color: [0.062, 0.064, 0.069], rough: 0.6 },
  white: { color: [0.72, 0.72, 0.7], rough: 0.34 },
  blue: { color: [0.12, 0.225, 0.35], rough: 0.32 },
  glass: { color: [0.006, 0.008, 0.012], rough: 0.05 },
  lamp: { color: [0.62, 0.8, 1.0], rough: 0.4, glow: 1.8 },
  ok: { color: [0.25, 0.85, 0.5], rough: 0.4, glow: 1.5 },
};
const Z = [0, 0, 1], Y = [0, 1, 0], X = [1, 0, 0];

// --- models: they stand on z = 0 and face the camera (-y) -------------------------

/** A security camera on a stand. About 5 tall, less `drop`. */
function cctv(s, t, drop = 0) {
  s.group(() => {
    s.round([0, 0.2, 0.09], 0.78, 0.18, M.dark, Z, 0.05);
    s.round([0, 0.2, 1.9 - drop / 2], 0.11, 3.6 - drop, M.aluminium);
    s.round([0, 0.2, 3.62 - drop], 0.19, 0.34, M.dark, Z, 0.05);
    s.sphere([0, 0.2, 3.92 - drop], 0.2, M.aluminium);
  });
  s.within([0, 0.05, 4.5 - drop], join(spin(Z, -56), spin(Y, 11)), () => s.group(() => {
    s.box([-0.1, 0, -0.42], [0.7, 0.42, 0.22], M.dark, 0.06);
    s.box([-0.12, 0, 0], [2.3, 0.98, 0.86], M.white, 0.2);
    s.box([-0.02, 0, 0.5], [2.62, 1.16, 0.07], M.white, 0.03); // sunshield
    s.box([-0.6, 0, 0.45], [0.9, 0.7, 0.06], M.dark, 0.02);
    s.box([1.04, 0, 0], [0.12, 0.84, 0.72], M.glass, 0.05);
    s.tube([1.12, 0, 0], 0.34, 0.25, 0.2, M.dark, X);
    s.round([1.1, 0, 0], 0.24, 0.1, M.glass, X, 0.03);
    s.sphere([0.97, 0, 0], 0.22, M.glass);
    s.box([-0.5, -0.495, 0.02], [0.7, 0.012, 0.07], M.blue, 0.004);
    s.box([0.75, -0.495, -0.22], [0.06, 0.012, 0.06], M.ok, 0.004);
  }));
}

/** A large studio microphone on a desk stand. About 4.6 tall. */
function mic(s) {
  s.group(() => {
    s.round([0, 0, 0.1], 0.95, 0.2, M.dark, Z, 0.06);
    s.round([0, 0, 0.55], 0.1, 0.9, M.nickel);
    s.round([0, 0, 1.0], 0.24, 0.22, M.dark, Z, 0.05);
  });
  s.within([0, 0, 1.05], spin([1, 0, 0], 5), () => s.group(() => {
    s.round([0, 0, 0.95], 0.6, 1.75, M.nickel, Z, 0.09);
    s.round([0, 0, 1.86], 0.63, 0.13, M.dark, Z, 0.04);
    s.capsule([0, 0, 2.45], 0.6, 0.62, M.mesh);
    s.round([0, 0, 2.55], 0.625, 0.07, M.nickel, Z, 0.03);
    for (const a of [35, 145, 270]) s.box([0.61 * Math.cos((a * Math.PI) / 180), 0.61 * Math.sin((a * Math.PI) / 180), 2.2], [0.06, 0.06, 0.7], M.nickel, 0.025);
    s.round([0, -0.6, 1.35], 0.1, 0.06, M.blue, Y, 0.02);
    s.box([0, -0.6, 0.95], [0.1, 0.05, 0.22], M.dark, 0.02);
  }));
}

/** A server cabinet with drive bays. About 5.4 tall. */
function cabinet(s) {
  const units = 11, w = 2.7, d = 2.7, u = 0.42, h = units * u + 0.5;
  s.group(() => {
    s.box([0, 0, h / 2 + 0.06], [w, d, h], M.coat, 0.06);
    s.box([w / 2 + 0.005, 0, h / 2 + 0.06], [0.03, d - 0.5, h - 0.6], M.punched, 0.01);
    for (const x of [-1.1, 1.1]) for (const y of [-1.1, 1.1]) s.round([x, y, 0.03], 0.13, 0.1, M.rubber, Z, 0.02);
    for (const x of [-1.24, 1.24]) s.box([x, -d / 2 - 0.02, h / 2 + 0.06], [0.1, 0.05, h - 0.2], M.aluminium, 0.02);
  });
  for (let i = 0; i < units; i++) s.group(() => {
    const z = 0.5 + i * u, y = -d / 2 - 0.03, kind = [0, 0, 1, 0, 2][i % 5];
    s.box([0, y, z], [2.34, 0.09, u - 0.05], kind === 1 ? M.punched : M.face, 0.02);
    if (kind === 0) for (let k = 0; k < 4; k++) {
      s.box([-0.83 + k * 0.46, y - 0.06, z], [0.41, 0.05, u - 0.15], M.tray, 0.015);
      s.box([-0.83 + k * 0.46, y - 0.095, z + 0.06], [0.28, 0.03, 0.035], M.nickel, 0.01);
    }
    if (kind === 2) for (let k = 0; k < 8; k++) s.box([-0.9 + k * 0.22, y - 0.05, z], [0.15, 0.03, 0.13], M.glass, 0.01);
    s.box([1.04, y - 0.05, z + 0.04], [0.055, 0.03, 0.055], i % 5 === 1 ? M.ok : M.lamp, 0.01);
    if (i % 2 === 0) s.mark(`led${i}`, [1.04, y - 0.07, z + 0.04]);
  });
}

/** A six-joint arm that holds a small block. `t` runs 0 to 1, one slow swing. */
function arm(s, t = 0) {
  const ease = (1 - Math.cos(Math.PI * t)) / 2;
  const cap = (p, r, y, w) => { // a joint: housing across the arm, with a colored cap on both ends
    s.round([p[0], y, p[2]], r, w, M.white, Y, 0.07);
    for (const e of [-1, 1]) {
      s.round([p[0], y + e * (w / 2 + 0.03), p[2]], r * 0.86, 0.1, M.blue, Y, 0.04);
      s.round([p[0], y + e * (w / 2 + 0.07), p[2]], r * 0.3, 0.05, M.dark, Y, 0.015);
    }
  };
  const link = (a, angle, length, r, y) => {
    const dir = [Math.sin((angle * Math.PI) / 180), 0, Math.cos((angle * Math.PI) / 180)], b = add(a, mul(dir, length));
    s.group(() => {
      s.round([(a[0] + b[0]) / 2, y, (a[2] + b[2]) / 2], r, length, M.aluminium, dir);
      for (const k of [0.27, 0.8]) s.round(add([a[0], y, a[2]], mul(dir, length * k)), r + 0.025, 0.09, M.dark, dir, 0.025);
    });
    return b;
  };
  s.group(() => {
    s.round([0, 0, 0.11], 0.95, 0.22, M.dark, Z, 0.05);
    for (let i = 0; i < 6; i++) s.round([0.78 * Math.cos(i * 1.047 + 0.3), 0.78 * Math.sin(i * 1.047 + 0.3), 0.24], 0.07, 0.06, M.nickel, Z, 0.02);
    s.round([0, 0, 0.62], 0.62, 0.85, M.aluminium, Z, 0.05);
  });
  s.within([0, 0, 0], spin(Z, 24 - 8 * ease), () => {
    const shoulder = [0, 0, 1.5];
    s.group(() => {
      s.round([0, 0, 1.32], 0.6, 0.8, M.white, Z, 0.1);
      cap(shoulder, 0.56, -0.1, 1.35);
    });
    const elbow = link(shoulder, -20 + 5 * ease, 2.3, 0.32, -0.62);
    s.group(() => cap(elbow, 0.45, -0.35, 1.15));
    const wrist = link(elbow, 72 + 7 * ease, 1.95, 0.26, -0.05);
    s.group(() => {
      cap(wrist, 0.34, -0.2, 0.92);
      s.round([wrist[0], -0.35, wrist[2] - 0.5], 0.27, 0.56, M.white, Z, 0.06);
      s.round([wrist[0], -0.35, wrist[2] - 0.83], 0.2, 0.14, M.nickel, Z, 0.03);
      s.box([wrist[0], -0.35, wrist[2] - 1.0], [0.8, 0.34, 0.24], M.dark, 0.05);
      for (const e of [-1, 1]) s.box([wrist[0] + e * 0.3, -0.35, wrist[2] - 1.32], [0.1, 0.26, 0.5], M.nickel, 0.03);
      s.box([wrist[0], -0.35, wrist[2] - 1.45], [0.5, 0.5, 0.5], M.blue, 0.05);
    });
  });
}

/** FAHAD in metal. `height` is the cap height. Returns the width. */
function wordmark(s, at, height) {
  const wide = { F: 0.62, A: 0.86, H: 0.74, D: 0.76 }, gap = 0.17;
  let x = 0;
  [..."FAHAD"].forEach((c, i, all) => {
    const w = wide[c] * height;
    s.group(() => s.letter(add(at, [x + w / 2, 0, 0]), c, w, height, height * 0.3, M.letter));
    // F leaves room at its lower right, so the A moves in.
    x += w + (c === "F" ? 0.05 : gap) * height;
  });
  return x - gap * height;
}

// --- scenes -------------------------------------------------------------------
// Each returns { camera, fade, build(t), clips }. A clip is a film strip of one moving part:
// { name, crop: [x, y, w, h], frames, loop } where loop means t covers a full cycle.

/** A pixel box around some world points. */
function around(camera, points, pad = 4) {
  const p = points.map((q) => camera.project(q)), xs = p.map((q) => q[0]), ys = p.map((q) => q[1]);
  const x = Math.floor(Math.min(...xs) - pad), y = Math.floor(Math.min(...ys) - pad);
  return [x, y, Math.ceil(Math.max(...xs) + pad) - x, Math.ceil(Math.max(...ys) + pad) - y];
}
/** The pixel box that holds everything that moves during a clip. */
function moving(camera, build) {
  const poses = [0, 0.25, 0.5, 0.75, 1].map((t) => build(t).prims);
  const spots = [];
  poses[0].forEach((p, i) => {
    if (poses.every((q) => Math.hypot(...sub(q[i].at, p.at), ...q[i].q.map((v, k) => v - p.q[k])) < 1e-6)) return;
    for (const q of poses) {
      const reach = Math.hypot(...q[i].half) + q[i].r, axis = turn(q[i].q, [0, 0, q[i].half[2]]), r = q[i].half[0] + q[i].r;
      for (const e of q[i].half[2] > r ? [-1, 1] : [0]) for (const side of [camera.right, camera.up]) for (const d of [-1, 1])
        spots.push(add(add(q[i].at, mul(axis, e)), mul(side, d * (e ? r : reach))));
    }
  });
  return around(camera, spots, 3);
}

/** A photo set: the name on its block, some models on plinths, or both. Positions are in image pixels. */
function studio({ width, height, span, name, props = [], fade, tilt = 13 }) {
  const view = { width, height, span, tilt, fov: 26, aperture: 0.1 };
  let camera = new Camera({ ...view, target: [0, 0, 0] });
  // Slide the camera up or down until the foot of the name sits exactly on top of the block.
  if (name) camera = new Camera({ ...view, target: [0, 0, name.block - camera.upright(...name.at, 1)[2]] });
  const build = (t) => {
    const s = new Scene();
    if (name) {
      const left = -span, right = camera.upright(name.end, name.at[1])[0];
      s.group(() => s.box([(left + right) / 2, 2.2, name.block / 2], [right - left, 4.4, name.block], M.stone, 0.08));
      wordmark(s, [camera.upright(...name.at, 1)[0], 1, name.block], name.size);
    }
    for (const [draw, px, py, high, yaw, size, base] of props) {
      const [x, y] = camera.ground(px, py);
      s.group(() => s.round([x, y, high / 2], base, high, M.plinth, Z, 0.06));
      s.within([x, y, high], spin(Z, yaw), () => draw(s, t), size);
    }
    return s;
  };
  const clips = props.some(([draw]) => draw === arm) ? [{ name: "arm", crop: moving(camera, build), frames: 26, loop: false }] : [];
  const [x, y] = camera.ground(...fade.at);
  return { camera, build, clips, fade: { at: [x, y], inner: fade.inner, outer: fade.outer, scale: fade.scale } };
}

// model: size, turn, plinth radius
const CARDS = {
  qwerty: [(s, t) => cctv(s, t, 1.5), 1.22, 0, 1.3], aura: [mic, 1.1, 0, 1.35], pulsestack: [cabinet, 0.88, 26, 1.75], autoquest: [arm, 1.0, 0, 1.3],
};
const NUDGE = { qwerty: -4, aura: 0, pulsestack: 0, autoquest: -20 }; // centers each model, plinth and all

const card = (key) => () => {
  const [draw, size, yaw, base] = CARDS[key];
  return studio({ width: 432, height: 176, span: 21.5, props: [[draw, 350 + NUDGE[key], 150, 0.35, yaw, size, base]],
    fade: { at: [350, 140], inner: 2.5, outer: 9, scale: [1, 0.5] } });
};
const smallCard = (key) => () => {
  const [draw, size, yaw, base] = CARDS[key];
  return studio({ width: 432, height: 330, span: 13.5, props: [[draw, 216 + NUDGE[key] * 1.35, 178, 0.35, yaw, size * 0.9, base * 0.95]],
    fade: { at: [216, 170], inner: 2.5, outer: 7.5, scale: [1, 0.5] } });
};

const SCENES = {
  hero: () => studio({
    width: 880, height: 360, span: 34, name: { at: [30, 146], end: 408, size: 2.75, block: 1.25 },
    props: [[cabinet, 506, 262, 0.45, 26, 1.26, 2.45], [cctv, 618, 226, 0.5, 0, 1.2, 1.2], [arm, 700, 300, 0.45, 0, 1.3, 1.65], [mic, 820, 318, 0.4, 0, 1.0, 1.25]],
    fade: { at: [520, 250], inner: 9, outer: 34, scale: [0.8, 0.8] },
  }),
  "hero-sm": () => studio({
    width: 432, height: 230, span: 17, name: { at: [28, 146], end: 412, size: 3.3, block: 1.35 },
    fade: { at: [216, 180], inner: 3, outer: 11, scale: [0.6, 1] },
  }),
  "hero-sm-set": () => studio({
    width: 432, height: 300, span: 19, tilt: 14,
    props: [[cabinet, 84, 224, 0.45, 26, 1.18, 2.3], [cctv, 190, 190, 0.5, 0, 1.14, 1.15], [arm, 262, 246, 0.45, 0, 1.2, 1.55], [mic, 372, 262, 0.4, 0, 0.95, 1.2]],
    fade: { at: [216, 215], inner: 7, outer: 15, scale: [0.6, 1] },
  }),
};
for (const key of Object.keys(CARDS)) {
  SCENES[`card-${key}`] = card(key);
  SCENES[`card-${key}-sm`] = smallCard(key);
}
