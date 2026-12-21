// The models, and one scene per README panel.

const M = {
  shell: { color: [0.78, 0.8, 0.82], rough: 0.32 },
  graphite: { color: [0.045, 0.052, 0.063], rough: 0.38 },
  black: { color: [0.012, 0.013, 0.016], rough: 0.12 },
  rubber: { color: [0.02, 0.02, 0.022], rough: 0.7 },
  asphalt: { color: [0.05, 0.055, 0.062], rough: 0.75 },
  steel: { color: [0.62, 0.65, 0.69], rough: 0.26, metal: 1 },
  gun: { color: [0.2, 0.22, 0.25], rough: 0.34, metal: 1 },
  plate: { color: [0.1, 0.115, 0.135], rough: 0.42, metal: 0.6 },
  sky: { color: [0.02, 0.36, 0.75], rough: 0.25 },
  paint: { color: [0.75, 0.77, 0.8], rough: 0.6 },
  glow: { color: [0.1, 0.62, 1.0], rough: 0.4, glow: 3.2 },
  soft: { color: [0.1, 0.62, 1.0], rough: 0.4, glow: 1.6 },
  green: { color: [0.1, 1.0, 0.45], rough: 0.4, glow: 3 },
  warm: { color: [1.0, 0.86, 0.6], rough: 0.4, glow: 4 },
  red: { color: [1.0, 0.08, 0.05], rough: 0.4, glow: 2.5 },
};
const Z = [0, 0, 1], Y = [0, 1, 0], X = [1, 0, 0], FLAT = [0, 0, 0, 1];
const YAW = spin(Z, -45); // the island is turned so one corner faces the camera
const FACE = spin(Z, 45); // undoes it, for models that should face the camera

// --- models, each standing on a pad of about 3.8 x 3.8 --------------------------

/** QWERTY: a security camera watching a car. */
function vision(s) {
  s.within([0, 0, 0], FACE, () => {
    const head = [-0.72, 0.5, 3.12], car = [0.55, -0.55, 0];
    s.group(() => {
      s.box([-1.5, 1.05, 0.06], [0.95, 0.95, 0.12], M.gun, 0.05);
      s.cylinder([-1.5, 1.05, 1.75], 0.13, 3.3, M.steel);
      s.cylinder([-1.5, 1.05, 0.2], 0.2, 0.2, M.gun);
      s.sphere([-1.5, 1.05, 3.4], 0.17, M.steel);
      s.capsule([-1.2, 0.85, 3.36], 0.09, 0.62, M.steel, [0.6, -0.4, -0.08]);
      const aim = unit([0.66, -0.74, -0.2]);
      const q = join(spin(Z, (Math.atan2(aim[1], aim[0]) * 180) / Math.PI), spin(Y, (Math.asin(-aim[2]) * 180) / Math.PI));
      s.within(head, q, () => {
        s.box([-0.05, 0, 0], [1.3, 0.92, 0.86], M.shell, 0.2);
        s.box([0.56, 0, 0], [0.2, 0.8, 0.74], M.black, 0.08);
        s.cylinder([0.64, 0, 0], 0.31, 0.14, M.gun, X);
        s.cylinder([0.66, 0, 0], 0.27, 0.14, M.glow, X);
        s.cylinder([0.68, 0, 0], 0.215, 0.14, M.black, X);
        s.sphere([0.63, 0, 0], 0.19, M.black);
        s.box([-0.3, -0.46, 0.05], [0.4, 0.03, 0.06], M.soft, 0.01);
      }, 0.95);
    });
    s.group(() => {
      for (const x of [-1.6, -0.55, 0.5, 1.55]) s.box([x, 0.42, 0.012], [0.6, 0.07, 0.02], M.paint, 0.005);
      s.box([0, -1.42, 0.012], [3.2, 0.05, 0.02], M.paint, 0.005);
    });
    s.group(() => s.within([car[0], car[1], 0], spin(Z, -14), () => {
      s.box([0, 0, 0.33], [1.62, 0.72, 0.26], M.shell, 0.1);
      s.box([0.02, 0, 0.22], [1.52, 0.7, 0.12], M.rubber, 0.05);
      s.box([-0.1, 0, 0.53], [0.86, 0.62, 0.3], M.black, 0.12);
      s.box([-0.12, 0, 0.665], [0.6, 0.54, 0.05], M.shell, 0.025);
      for (const x of [-0.5, 0.5]) for (const y of [-0.33, 0.33]) {
        s.cylinder([x, y, 0.17], 0.17, 0.13, M.rubber, Y);
        s.cylinder([x, y, 0.17], 0.1, 0.14, M.steel, Y);
      }
      for (const y of [-0.24, 0.24]) {
        s.box([0.8, y, 0.36], [0.04, 0.14, 0.06], M.warm, 0.015);
        s.box([-0.8, y, 0.37], [0.04, 0.14, 0.05], M.red, 0.015);
      }
      for (const [i, p] of [[-0.85, -0.42, 0], [0.85, -0.42, 0], [-0.85, 0.42, 0.75], [0.85, 0.42, 0.75]].entries()) s.mark(`car${i}`, p);
    }));
  });
}

/** Aura: a studio microphone and a row of sound bars. `t` runs 0 to 1. */
function voice(s, t = 0) {
  s.within([0, 0, 0], FACE, () => {
    s.group(() => {
      s.cylinder([-1.0, -0.1, 0.05], 0.55, 0.1, M.gun);
      s.cylinder([-1.0, -0.1, 0.6], 0.06, 1.1, M.steel);
      s.cylinder([-1.0, -0.1, 1.16], 0.2, 0.1, M.gun);
      s.capsule([-1.0, -0.1, 1.6], 0.36, 0.5, M.graphite);
      s.cylinder([-1.0, -0.1, 2.02], 0.385, 0.09, M.glow);
      s.capsule([-1.0, -0.1, 2.42], 0.375, 0.5, M.steel);
      for (let i = 0; i < 5; i++) s.cylinder([-1.0, -0.1, 2.2 + i * 0.13], 0.387, 0.025, M.gun);
      s.box([-1.0, -0.47, 1.5], [0.1, 0.03, 0.1], M.soft, 0.02);
    });
    s.group(() => {
      const tall = [1.0, 1.75, 2.35, 1.6, 0.95], swing = [0.45, 0.7, 0.75, 0.65, 0.4];
      tall.forEach((h, i) => {
        const wave = Math.sin(2 * Math.PI * (t + i * 0.27)) * 0.65 + Math.sin(4 * Math.PI * (t - i * 0.19)) * 0.35;
        const z = h + wave * swing[i];
        const x = -0.2 + i * 0.47, y = 0.25 - i * 0.12;
        s.box([x, y, z / 2 - 0.05], [0.33, 0.33, z], i % 2 ? M.sky : M.shell, 0.07);
        s.box([x, y, z - 0.04], [0.35, 0.35, 0.06], M.soft, 0.03);
      });
    });
  });
}

/** PulseStack: server racks. */
function data(s) {
  const racks = [[-0.95, 0.95, 9], [0.95, 0.95, 7], [-0.95, -0.95, 6], [0.95, -0.95, 4]];
  racks.forEach(([x, y, units], n) => s.group(() => {
    const h = units * 0.32 + 0.24;
    s.box([x, y, h / 2], [1.45, 1.4, h], M.graphite, 0.05);
    s.box([x, y, h + 0.015], [1.25, 1.2, 0.05], M.gun, 0.02);
    for (let i = 0; i < units; i++) {
      const z = 0.28 + i * 0.32;
      s.box([x, y - 0.7, z], [1.24, 0.07, 0.25], i % 3 === 1 ? M.gun : M.plate, 0.02);
      s.box([x - 0.2, y - 0.735, z], [0.62, 0.02, 0.05], M.black, 0.008);
      s.box([x + 0.32, y - 0.738, z], [0.07, 0.02, 0.07], (i + n) % 4 === 2 ? M.green : M.glow, 0.01);
      s.box([x + 0.47, y - 0.738, z], [0.07, 0.02, 0.07], M.soft, 0.01);
      s.box([x + 0.7, y, z], [0.07, 1.0, 0.06], M.black, 0.02);
      if ((i + n) % 2 === 0) s.mark(`led${n}_${i}`, [x + 0.32, y - 0.75, z]);
    }
  }));
}

/** AutoQuest: a robot arm carrying a block. `t` runs 0 to 1, one swing. */
function robot(s, t = 0) {
  const ease = (1 - Math.cos(Math.PI * t)) / 2;
  s.within([0, 0, 0], FACE, () => {
    s.group(() => {
      s.box([1.35, 0.55, 0.3], [0.6, 0.6, 0.6], M.sky, 0.06);
      s.box([-1.45, -0.1, 0.22], [0.44, 0.44, 0.44], M.shell, 0.05);
      s.box([-1.4, 0.75, 0.3], [0.6, 0.6, 0.6], M.sky, 0.06);
    });
    s.within([-0.25, 0, 0], spin(Z, -16 + 22 * ease), () => s.group(() => {
      s.cylinder([0, 0, 0.09], 0.72, 0.18, M.gun);
      s.cylinder([0, 0, 0.2], 0.62, 0.05, M.glow);
      s.cylinder([0, 0, 0.42], 0.55, 0.42, M.shell);
      s.box([0, 0, 0.82], [0.62, 0.66, 0.5], M.shell, 0.12);
      const limb = (from, angle, length, wide) => {
        const dir = [Math.sin((angle * Math.PI) / 180), 0, Math.cos((angle * Math.PI) / 180)];
        const to = add(from, mul(dir, length));
        s.box(mul(add(from, to), 0.5), [wide, wide * 0.95, length], M.shell, 0.1, spin(Y, angle));
        s.box(add(mul(add(from, to), 0.5), [0, -wide * 0.49, 0]), [wide * 0.32, 0.03, length * 0.62], M.soft, 0.012, spin(Y, angle));
        return to;
      };
      const joint = (p, r, w) => {
        s.cylinder(p, r, w, M.gun, Y);
        s.cylinder([p[0], p[1], p[2]], r * 0.62, w + 0.05, M.steel, Y);
      };
      const shoulder = [0, 0, 1.02];
      const a1 = -26 + 20 * ease, a2 = 78 + 14 * ease;
      const elbow = limb(shoulder, a1, 1.55, 0.42);
      const wrist = limb(elbow, a2, 1.35, 0.34);
      joint(shoulder, 0.34, 0.62);
      joint(elbow, 0.28, 0.54);
      joint(wrist, 0.2, 0.42);
      s.cylinder(add(wrist, [0, 0, -0.26]), 0.12, 0.26, M.steel);
      s.box(add(wrist, [0, 0, -0.42]), [0.56, 0.26, 0.1], M.gun, 0.03);
      for (const x of [-0.24, 0.24]) s.box(add(wrist, [x, 0, -0.62]), [0.07, 0.22, 0.36], M.gun, 0.02);
      s.box(add(wrist, [0, 0, -0.74]), [0.4, 0.4, 0.4], M.sky, 0.04);
    }));
  });
}

const GLYPHS = {
  F: ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
  A: ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
  H: ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
  D: ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
  B: ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
  C: ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
  "?": ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
};

/** Letters made of blocks, standing on the ground with the lower-left corner at `at`. */
function blocks(s, word, at, pitch, mat = M.shell) {
  [...word].forEach((letter, n) => s.group(() => GLYPHS[letter].forEach((row, r) => [...row].forEach((bit, c) => {
    if (bit === "1") s.box(add(at, [(n * 6 + c + 0.5) * pitch, 0, (6.5 - r) * pitch]), [pitch * 0.97, pitch * 1.5, pitch * 0.97], mat, pitch * 0.12);
  }))));
  const width = (word.length * 6 - 1) * pitch;
  s.group(() => s.box(add(at, [width / 2, -pitch * 1.25, 0.03]), [width, pitch * 0.22, 0.06], M.glow, 0.02));
}

const STATIONS = { qwerty: [vision, -1, 1], aura: [voice, 1, 1], pulsestack: [data, -1, -1], autoquest: [robot, 1, -1] };

/** The island with all four stations. */
function island(s, at, t) {
  s.within(at, YAW, () => {
    s.group(() => {
      s.box([0, 0, 0.25], [10.4, 10.4, 0.5], M.plate, 0.12);
      s.box([0, 0, 0.12], [10.5, 10.5, 0.05], M.soft, 0.02);
    });
    s.within([0, 0, 0.5], FLAT, () => {
      s.group(() => {
        for (const e of [-1, 1]) {
          s.box([e * 3.15, 0, 0.01], [3.9, 0.07, 0.03], M.soft, 0.01);
          s.box([0, e * 3.15, 0.01], [0.07, 3.9, 0.03], M.soft, 0.01);
        }
        s.box([0, 0, 0.1], [1.5, 1.5, 0.2], M.black, 0.05);
        s.box([0, 0, 0.21], [1.0, 1.0, 0.05], M.gun, 0.02);
        for (const e of [-1, 1]) {
          s.box([e * 0.62, 0, 0.205], [0.05, 1.29, 0.03], M.glow, 0.01);
          s.box([0, e * 0.62, 0.205], [1.29, 0.05, 0.03], M.glow, 0.01);
        }
      });
      for (const [name, [draw, x, y]] of Object.entries(STATIONS)) {
        s.group(() => s.box([x * 2.85, y * 2.85, 0.05], [4.1, 4.1, 0.14], name === "qwerty" ? M.asphalt : M.graphite, 0.05));
        s.within([x * 2.85, y * 2.85, 0.12], FLAT, () => draw(s, t));
      }
      for (const [name, p] of Object.entries({ east: X, west: [-1, 0, 0], north: Y, south: [0, -1, 0] })) {
        s.mark(`${name}0`, add(mul(p, 5.0), [0, 0, 0.03]));
        s.mark(`${name}1`, add(mul(p, 1.0), [0, 0, 0.03]));
      }
    });
  });
}

// --- one scene per panel ----------------------------------------------------
// Each returns { camera, fade, build(t), clips }. A clip is a film strip of one moving part:
// { name, crop: [x, y, w, h], frames, loop } where loop means t covers a full cycle.

/** A pixel box around some world points. */
function around(camera, points, pad = 4) {
  const p = points.map((q) => camera.project(q)), xs = p.map((q) => q[0]), ys = p.map((q) => q[1]);
  const x = Math.floor(Math.min(...xs) - pad), y = Math.floor(Math.min(...ys) - pad);
  return [x, y, Math.ceil(Math.max(...xs) + pad) - x, Math.ceil(Math.max(...ys) + pad) - y];
}
const corners = ([x0, y0, z0], [x1, y1, z1]) => [x0, x1].flatMap((x) => [y0, y1].flatMap((y) => [z0, z1].map((z) => [x, y, z])));
const REACH = { aura: corners([-0.5, -0.75, 0], [2.0, 0.6, 3.15]), autoquest: corners([-1.2, -0.9, 0], [2.05, 0.9, 2.95]) };
const FILM = { aura: { frames: 24, loop: true }, autoquest: { frames: 28, loop: false } };

function hero(width, height, target, span, letters, pitch, center) {
  const camera = new Camera({ width, height, target, span, tilt: 31, aperture: 0.1 });
  const build = (t) => {
    const s = new Scene();
    blocks(s, "FAHAD", camera.ground(...letters), pitch);
    island(s, center, t);
    return s;
  };
  const clips = ["aura", "autoquest"].map((name) => {
    const [, x, y] = STATIONS[name], base = add(center, add(turn(YAW, [x * 2.85, y * 2.85, 0]), [0, 0, 0.62]));
    return { name, crop: around(camera, REACH[name].map((p) => add(p, base)), 5), ...FILM[name] };
  });
  return { camera, build, clips, fade: { at: [center[0] * 0.6, center[1] * 0.6 + 1], inner: 6, outer: 24, scale: [0.8, 0.85] } };
}

function station(key, width, height, target, span) {
  const camera = new Camera({ width, height, target, span, tilt: 27, aperture: 0.05 });
  const build = (t) => {
    const s = new Scene();
    s.within([0, 0, 0], YAW, () => {
      s.group(() => {
        s.box([0, 0, 0.15], [4.5, 4.5, 0.3], M.plate, 0.08);
        s.box([0, 0, 0.09], [4.56, 4.56, 0.04], M.soft, 0.015);
        s.box([0, 0, 0.3], [4.1, 4.1, 0.08], key === "qwerty" ? M.asphalt : M.graphite, 0.03);
      });
      s.within([0, 0, 0.34], FLAT, () => STATIONS[key][0](s, t));
    });
    return s;
  };
  const clips = FILM[key] ? [{ name: key, crop: around(camera, REACH[key].map((p) => add(p, [0, 0, 0.34])), 5), ...FILM[key] }] : [];
  return { camera, build, clips, fade: { at: [0, 0], inner: 3.2, outer: 8.5 } };
}

/** Six platforms that rise to the right. */
function stage() {
  const camera = new Camera({ width: 880, height: 288, target: [0, 0, 0], span: 40, tilt: 30 });
  const build = () => {
    const s = new Scene();
    for (let i = 0; i < 6; i++) {
      const p = camera.ground(90 + i * 140, 128 - i * 7, 0.45);
      s.within([p[0], p[1], 0], YAW, () => s.group(() => {
        s.box([0, 0, 0.2], [3.3, 3.3, 0.4], i === 5 ? M.sky : M.plate, 0.1);
        s.box([0, 0, 0.1], [3.36, 3.36, 0.05], M.glow, 0.02);
        s.box([0, 0, 0.41], [2.7, 2.7, 0.06], i === 5 ? M.shell : M.graphite, 0.03);
        for (const [n, c] of [[-1.35, -1.35], [1.35, -1.35], [1.35, 1.35], [-1.35, 1.35]].entries()) s.mark(`tile${i}_${n}`, [...c, 0.45]);
      }));
    }
    return s;
  };
  return { camera, build, clips: [], fade: { at: [0, 0], inner: 6, outer: 21, scale: [0.9, 2.2] } };
}

/** Blocks with letters set into the front. */
function quiz(width, height, target, span, step) {
  const camera = new Camera({ width, height, target, span, tilt: 24, aperture: 0.05 });
  const build = () => {
    const s = new Scene();
    [..."ABC?"].forEach((letter, i) => s.within([(i - 1.5) * step, 0, 0], spin(Z, [14, -9, 11, -16][i]), () => {
      const last = letter === "?";
      s.group(() => {
        s.box([0, 0, 1], [2, 2, 2], last ? M.sky : M.shell, 0.16);
        GLYPHS[letter].forEach((row, r) => [...row].forEach((bit, c) => {
          if (bit === "1") s.box([(c - 2) * 0.2, -1.0, 1 + (3 - r) * 0.2], [0.19, 0.05, 0.19], last ? M.shell : M.black, 0.02);
        }));
      });
    }));
    return s;
  };
  return { camera, build, clips: [], fade: { at: [0, 0], inner: 5, outer: 13, scale: [0.8, 1.2] } };
}

/** One cube with a transparent background. */
function sprite(mat) {
  const camera = new Camera({ width: 40, height: 40, target: [0, 0, 0], span: 2.2, tilt: 30 });
  const build = () => {
    const s = new Scene();
    s.within([0, 0, 0], spin(Z, -45), () => s.group(() => s.box([0, 0, 0], [1.3, 1.3, 1.3], mat, 0.12)));
    return s;
  };
  return { camera, build, clips: [], floor: false, scale: 4 };
}

const SCENES = {
  hero: () => hero(880, 360, [0, 0, 0.6], 34, [30, 116], 0.345, [8.55, 0.2, 0]),
  "hero-sm": () => hero(432, 634, [0, 0, 0.6], 18.4, [30, 124], 0.532, [0, -9.2, 0]),
  "card-qwerty": () => station("qwerty", 432, 210, [-5.88, 0, -0.37], 20.5),
  "card-aura": () => station("aura", 432, 210, [-5.88, 0, -0.37], 20.5),
  "card-pulsestack": () => station("pulsestack", 432, 210, [-5.88, 0, -0.37], 20.5),
  "card-autoquest": () => station("autoquest", 432, 210, [-5.88, 0, -0.37], 20.5),
  "card-qwerty-sm": () => station("qwerty", 432, 330, [0, 0, -1.4], 15),
  "card-aura-sm": () => station("aura", 432, 330, [0, 0, -1.4], 15),
  "card-pulsestack-sm": () => station("pulsestack", 432, 330, [0, 0, -1.4], 15),
  "card-autoquest-sm": () => station("autoquest", 432, 330, [0, 0, -1.4], 15),
  stage,
  game: () => quiz(880, 128, [-10.4, 0, 1.0], 36, 2.9),
  "game-sm": () => quiz(432, 206, [0, 0, -0.9], 17, 3.1),
  "cube-sky": () => sprite(M.sky),
  "cube-shell": () => sprite(M.shell),
  "cube-gun": () => sprite(M.plate),
};
