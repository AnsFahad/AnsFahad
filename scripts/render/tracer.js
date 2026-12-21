// A small path tracer that runs on the GPU in WebGL2. No dependencies.
// World axes: x right, y away from the camera, z up. The camera looks along +y and down.

const FRAGMENT = `#version 300 es
precision highp float;
precision highp int;
uniform highp sampler2D prims, groups;
uniform int groupCount, frame;
uniform vec2 full, corner;      // full image size, and the lower-left corner of the crop, in pixels
uniform vec3 eye, right, up, forward;
uniform float halfWidth, focus, aperture;
uniform vec3 lightDir[4], lightColor[4];
uniform vec2 lightSize[4];
uniform vec4 fade;              // ground fade: center x, y, inner and outer radius
uniform vec2 fadeScale;
uniform bool ground;
out vec4 color;

const float PI = 3.14159265;
uint state;
float rnd() {
  state = state * 747796405u + 2891336453u;
  uint w = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
  return float((w >> 22u) ^ w) / 4294967296.0;
}
vec3 turn(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
vec3 unturn(vec4 q, vec3 v) { return turn(vec4(-q.xyz, q.w), v); }
vec4 cell(int prim, int k) { return texelFetch(prims, ivec2(k, prim), 0); }

// Intersections in the primitive's own space. All return -1 on a miss.
float roundBox(vec3 ro, vec3 rd, vec3 size, float r) {
  vec3 m = 1.0 / rd, n = m * ro, k = abs(m) * (size + r);
  vec3 t1 = -n - k, t2 = -n + k;
  float near = max(max(t1.x, t1.y), t1.z), far = min(min(t2.x, t2.y), t2.z);
  if (near > far || near < 0.0) return -1.0;
  vec3 p = ro + near * rd, s = sign(p);
  ro *= s; rd *= s; p = p * s - size;
  p = max(p, p.yzx);
  if (min(min(p.x, p.y), p.z) < 0.0) return near;
  vec3 oc = ro - size, dd = rd * rd, oo = oc * oc, od = oc * rd;
  float r2 = r * r, t = 1e9, b, c, h, a;
  b = od.x + od.y + od.z; c = oo.x + oo.y + oo.z - r2; h = b * b - c;
  if (h > 0.0) t = -b - sqrt(h);
  a = dd.y + dd.z; b = od.y + od.z; c = oo.y + oo.z - r2; h = b * b - a * c;
  if (h > 0.0) { h = (-b - sqrt(h)) / a; if (h > 0.0 && h < t && abs(ro.x + rd.x * h) < size.x) t = h; }
  a = dd.z + dd.x; b = od.z + od.x; c = oo.z + oo.x - r2; h = b * b - a * c;
  if (h > 0.0) { h = (-b - sqrt(h)) / a; if (h > 0.0 && h < t && abs(ro.y + rd.y * h) < size.y) t = h; }
  a = dd.x + dd.y; b = od.x + od.y; c = oo.x + oo.y - r2; h = b * b - a * c;
  if (h > 0.0) { h = (-b - sqrt(h)) / a; if (h > 0.0 && h < t && abs(ro.z + rd.z * h) < size.z) t = h; }
  return t > 1e8 ? -1.0 : t;
}
float sphere(vec3 ro, vec3 rd, float r) {
  float b = dot(ro, rd), h = b * b - dot(ro, ro) + r * r;
  return h < 0.0 ? -1.0 : -b - sqrt(h);
}
float cylinder(vec3 ro, vec3 rd, float r, float z) {
  float a = dot(rd.xy, rd.xy), b = dot(ro.xy, rd.xy), c = dot(ro.xy, ro.xy) - r * r, h = b * b - a * c;
  float t = -1.0;
  if (h > 0.0) { float s = (-b - sqrt(h)) / a; if (s > 0.0 && abs(ro.z + s * rd.z) < z) t = s; }
  float cap = (-sign(rd.z) * z - ro.z) / rd.z;
  vec2 q = ro.xy + cap * rd.xy;
  if (cap > 0.0 && dot(q, q) < r * r && (t < 0.0 || cap < t)) t = cap;
  return t;
}
float capsule(vec3 ro, vec3 rd, float r, float z) {
  float a = dot(rd.xy, rd.xy), b = dot(ro.xy, rd.xy), c = dot(ro.xy, ro.xy) - r * r, h = b * b - a * c, t = 1e9;
  if (h > 0.0) { float s = (-b - sqrt(h)) / a; if (s > 0.0 && abs(ro.z + s * rd.z) < z) t = s; }
  float u = sphere(ro - vec3(0, 0, z), rd, r), v = sphere(ro + vec3(0, 0, z), rd, r);
  if (u > 0.0) t = min(t, u);
  if (v > 0.0) t = min(t, v);
  return t > 1e8 ? -1.0 : t;
}

// Nearest hit. id is -1 for nothing and -2 for the ground.
float hit(vec3 ro, vec3 rd, float limit, bool any, out int id) {
  float best = limit;
  id = -1;
  if (ground && rd.z < 0.0) { float t = -ro.z / rd.z; if (t > 0.0 && t < best) { best = t; id = -2; } }
  for (int g = 0; g < groupCount; g++) {
    vec4 ball = texelFetch(groups, ivec2(0, g), 0);
    vec3 oc = ro - ball.xyz;
    float b = dot(oc, rd), c = dot(oc, oc) - ball.w * ball.w;
    if (c > 0.0 && (b > 0.0 || b * b < c)) continue;
    vec4 range = texelFetch(groups, ivec2(1, g), 0);
    int end = int(range.x + range.y);
    for (int i = int(range.x); i < end; i++) {
      vec4 A = cell(i, 0), B = cell(i, 1), q = cell(i, 2);
      vec3 o = ro - A.xyz;
      float bb = dot(o, rd), reach = length(B.xyz) + B.w;
      if (dot(o, o) - bb * bb > reach * reach) continue;
      o = unturn(q, o);
      vec3 d = unturn(q, rd);
      float t = A.w < 0.5 ? roundBox(o, d, B.xyz, B.w) : A.w < 1.5 ? sphere(o, d, B.x)
              : A.w < 2.5 ? cylinder(o, d, B.x, B.z) : capsule(o, d, B.x, B.z);
      if (t > 0.0 && t < best) { best = t; id = i; if (any) return best; }
    }
  }
  return best;
}
vec3 normalOf(int id, vec3 p) {
  vec4 A = cell(id, 0), B = cell(id, 1), q = cell(id, 2);
  vec3 o = unturn(q, p - A.xyz), n;
  if (A.w < 0.5) n = sign(o) * normalize(max(abs(o) - B.xyz, 0.0) + 1e-9);
  else if (A.w < 1.5) n = normalize(o);
  else if (A.w < 2.5) n = abs(o.z) > B.z - 1e-3 ? vec3(0, 0, sign(o.z)) : vec3(normalize(o.xy), 0);
  else n = normalize(o - vec3(0, 0, clamp(o.z, -B.z, B.z)));
  return turn(q, n);
}

void frameOf(vec3 n, out vec3 t, out vec3 b) {
  t = normalize(abs(n.z) < 0.99 ? cross(n, vec3(0, 0, 1)) : cross(n, vec3(1, 0, 0)));
  b = cross(n, t);
}
vec3 softboxes(vec3 rd) {
  vec3 sum = vec3(0);
  for (int i = 0; i < 4; i++) {
    float c = dot(rd, lightDir[i]);
    if (c <= 0.0) continue;
    vec3 t, b; frameOf(lightDir[i], t, b);
    vec3 p = rd / c;
    vec2 e = abs(vec2(dot(p, t), dot(p, b))) / lightSize[i];
    if (max(e.x, e.y) < 1.0) sum += lightColor[i];
  }
  return sum;
}
vec3 sky(vec3 rd) { return mix(vec3(0.010, 0.012, 0.016), vec3(0.05, 0.065, 0.09), max(rd.z, 0.0)); }

vec4 trace(vec3 ro, vec3 rd) {
  vec3 sum = vec3(0), weight = vec3(1);
  float alpha = 0.0;
  bool seeLights = true;
  for (int bounce = 0; bounce < 7; bounce++) {
    int id;
    float t = hit(ro, rd, 1e4, false, id);
    if (id == -1) {
      if (bounce == 0) return vec4(0);
      sum += weight * (sky(rd) + (seeLights ? softboxes(rd) : vec3(0)));
      break;
    }
    vec3 p = ro + t * rd, n = vec3(0, 0, 1), base = vec3(0.007, 0.009, 0.012);
    float rough = 0.24, metal = 0.0;
    if (bounce == 0) alpha = 1.0;
    if (id == -2) {
      if (bounce == 0) alpha = 1.0 - smoothstep(fade.z, fade.w, length((p.xy - fade.xy) * fadeScale));
      if (alpha <= 0.0) return vec4(0);
    } else {
      n = normalOf(id, p);
      vec4 C = cell(id, 3), D = cell(id, 4);
      base = C.rgb; rough = C.a; metal = D.x;
      if (D.y > 0.0) {
        vec3 e = base * D.y;
        sum += weight * (bounce == 0 ? e : min(e, vec3(6.0)));
        if (D.y > 1.0) break;
      }
    }
    if (dot(n, rd) > 0.0) n = -n;
    vec3 v = -rd, f0 = mix(vec3(id == -2 ? 0.03 : 0.045), base, metal);
    float nv = max(dot(n, v), 1e-3);
    vec3 fresnel = f0 + (1.0 - f0) * pow(1.0 - nv, 5.0) * (1.0 - rough * 0.7);
    float chance = clamp(max(fresnel.r, max(fresnel.g, fresnel.b)), 0.1, 1.0);
    if (metal > 0.95) chance = 1.0;
    vec3 tx, ty; frameOf(n, tx, ty);
    ro = p + n * 2e-3;
    if (rnd() < chance) {
      // GGX, sampling the visible normals
      float a = rough * rough;
      vec3 vh = normalize(vec3(a * dot(v, tx), a * dot(v, ty), nv));
      float len = dot(vh.xy, vh.xy);
      vec3 T1 = len > 0.0 ? vec3(-vh.y, vh.x, 0) / sqrt(len) : vec3(1, 0, 0), T2 = cross(vh, T1);
      float r = sqrt(rnd()), phi = 2.0 * PI * rnd(), a1 = r * cos(phi), a2 = r * sin(phi), s = 0.5 * (1.0 + vh.z);
      a2 = (1.0 - s) * sqrt(max(1.0 - a1 * a1, 0.0)) + s * a2;
      vec3 nh = a1 * T1 + a2 * T2 + sqrt(max(0.0, 1.0 - a1 * a1 - a2 * a2)) * vh;
      nh = normalize(vec3(a * nh.x, a * nh.y, max(1e-6, nh.z)));
      vec3 h = nh.x * tx + nh.y * ty + nh.z * n;
      rd = reflect(-v, h);
      float nl = dot(n, rd);
      if (nl <= 0.0) break;
      float shade = 2.0 * nl / (nl + sqrt(a * a + (1.0 - a * a) * nl * nl));
      vec3 F = f0 + (1.0 - f0) * pow(1.0 - max(dot(v, h), 0.0), 5.0);
      weight *= F * shade / chance;
      seeLights = true;
    } else {
      weight *= base * (1.0 - metal) * (1.0 - fresnel) / (1.0 - chance);
      int i = int(rnd() * 4.0);
      vec3 lt, lb; frameOf(lightDir[i], lt, lb);
      vec2 e = (vec2(rnd(), rnd()) * 2.0 - 1.0) * lightSize[i];
      vec3 l = normalize(lightDir[i] + lt * e.x + lb * e.y);
      float nl = dot(n, l), c = dot(l, lightDir[i]);
      if (nl > 0.0) {
        int other; hit(ro, l, 1e4, true, other);
        if (other == -1) sum += weight * lightColor[i] * nl / PI * 4.0 * (4.0 * lightSize[i].x * lightSize[i].y * c * c * c);
      }
      float r = sqrt(rnd()), phi = 2.0 * PI * rnd();
      rd = normalize(tx * r * cos(phi) + ty * r * sin(phi) + n * sqrt(max(0.0, 1.0 - r * r)));
      seeLights = false;
    }
    if (bounce > 2) {
      float keep = min(0.95, max(weight.r, max(weight.g, weight.b)));
      if (rnd() > keep) break;
      weight /= keep;
    }
  }
  return vec4(min(sum, vec3(12.0)) * alpha, alpha);
}

void main() {
  state = uint(gl_FragCoord.x) * 1973u + uint(gl_FragCoord.y) * 9277u + uint(frame) * 26699u + 1u;
  for (int i = 0; i < 3; i++) rnd();
  vec2 jitter = vec2(rnd() + rnd(), rnd() + rnd()) - 1.0;
  vec2 px = (gl_FragCoord.xy - 0.5 + corner + 0.5 + jitter * 0.75) / full * 2.0 - 1.0;
  vec3 d = normalize(forward + right * px.x * halfWidth + up * px.y * halfWidth * full.y / full.x);
  vec3 target = eye + d * focus / dot(d, forward);
  float r = sqrt(rnd()) * aperture, phi = 2.0 * PI * rnd();
  vec3 ro = eye + (right * cos(phi) + up * sin(phi)) * r;
  color = trace(ro, normalize(target - ro));
  if (any(isnan(color)) || any(isinf(color))) color = vec4(0);
}`;

// --- small vector helpers ---------------------------------------------------
const add = (a, b) => a.map((v, i) => v + b[i]);
const sub = (a, b) => a.map((v, i) => v - b[i]);
const mul = (a, s) => a.map((v) => v * s);
const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a) => mul(a, 1 / Math.hypot(...a));
const spin = (axis, degrees) => {
  const h = (degrees * Math.PI) / 360;
  return [...mul(unit(axis), Math.sin(h)), Math.cos(h)];
};
const join = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
];
const turn = (q, v) => {
  const u = q.slice(0, 3);
  return add(v, mul(cross(u, add(cross(u, v), mul(v, q[3]))), 2));
};
/** The rotation that takes direction a to direction b. */
const between = (a, b) => {
  const q = [...cross(a, b), 1 + dot(a, b)];
  return mul(q, 1 / Math.hypot(...q));
};

// --- scene ------------------------------------------------------------------
class Scene {
  constructor() {
    this.prims = [];
    this.groups = [];
    this.frame = { at: [0, 0, 0], q: [0, 0, 0, 1], s: 1 };
    this.marks = {};
  }
  /** Run `draw` in a frame that is moved, turned and scaled. */
  within(at, q, draw, s = 1) {
    const old = this.frame;
    this.frame = { at: this.point(at), q: join(old.q, q), s: old.s * s };
    draw(this);
    this.frame = old;
  }
  point(p) { return add(this.frame.at, turn(this.frame.q, mul(p, this.frame.s))); }
  /** Objects drawn inside a group share one bounding sphere, so rays can skip them together. */
  group(draw) {
    const start = this.prims.length;
    draw(this);
    const items = this.prims.slice(start);
    if (!items.length) return;
    const center = [0, 1, 2].map((k) => (Math.min(...items.map((p) => p.at[k])) + Math.max(...items.map((p) => p.at[k]))) / 2);
    const radius = Math.max(...items.map((p) => Math.hypot(...sub(p.at, center)) + Math.hypot(...p.half) + p.r));
    this.groups.push([...center, radius, start, items.length, 0, 0]);
  }
  put(type, at, half, r, mat, q = [0, 0, 0, 1]) {
    const s = this.frame.s;
    this.prims.push({ type, at: this.point(at), half: mul(half, s), r: r * s, q: join(this.frame.q, q), mat });
  }
  /** A box given by its center and full size, with rounded edges. */
  box(at, size, mat, r = 0.04, q) {
    r = Math.min(r, ...size.map((v) => v / 2 - 1e-3));
    this.put(0, at, size.map((v) => v / 2 - r), r, mat, q);
  }
  sphere(at, r, mat) { this.put(1, at, [r, 0, 0], 0, mat); }
  cylinder(at, r, length, mat, axis = [0, 0, 1]) { this.put(2, at, [r, 0, length / 2], 0, mat, between([0, 0, 1], unit(axis))); }
  capsule(at, r, length, mat, axis = [0, 0, 1]) { this.put(3, at, [r, 0, length / 2], r, mat, between([0, 0, 1], unit(axis))); }
  mark(name, p) { this.marks[name] = this.point(p); }
}

class Camera {
  /** `span` is how many world units the image is wide at the target. */
  constructor({ width, height, target, span, tilt = 30, fov = 16, aperture = 0 }) {
    Object.assign(this, { width, height, aperture });
    const e = (tilt * Math.PI) / 180;
    this.forward = [0, Math.cos(e), -Math.sin(e)];
    this.right = [1, 0, 0];
    this.up = cross(this.right, this.forward);
    this.halfWidth = Math.tan((fov * Math.PI) / 360);
    this.focus = span / 2 / this.halfWidth;
    this.eye = sub(target, mul(this.forward, this.focus));
  }
  project(p) {
    const d = sub(p, this.eye), z = dot(d, this.forward) * this.halfWidth;
    return [((dot(d, this.right) / z + 1) / 2) * this.width, ((1 - (dot(d, this.up) / z) * (this.width / this.height)) / 2) * this.height];
  }
  /** The ground point (at height z) that appears at a pixel. */
  ground(x, y, z = 0) {
    const a = (x / this.width) * 2 - 1, b = 1 - (y / this.height) * 2;
    const d = add(this.forward, add(mul(this.right, a * this.halfWidth), mul(this.up, (b * this.halfWidth * this.height) / this.width)));
    return add(this.eye, mul(d, (z - this.eye[2]) / d[2]));
  }
}

// --- renderer ---------------------------------------------------------------
const LIGHTS = [
  { dir: [-0.62, -0.5, 0.75], color: [5.6, 5.4, 5.1], size: [0.42, 0.36] }, // key
  { dir: [0.75, 0.75, 0.42], color: [2.2, 4.4, 7.0], size: [0.55, 0.2] }, // cool rim from behind
  { dir: [-0.85, 0.7, 0.35], color: [1.6, 2.6, 3.8], size: [0.35, 0.22] }, // second rim
  { dir: [0.15, 0.25, 1.0], color: [0.9, 1.0, 1.15], size: [0.8, 0.6] }, // overhead fill
];

let gl, program, target;
function setup() {
  gl = document.createElement("canvas").getContext("webgl2", { powerPreference: "high-performance" });
  if (!gl.getExtension("EXT_color_buffer_float") || !gl.getExtension("EXT_float_blend")) throw new Error("no float targets");
  const shader = (type, source) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, source);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  program = gl.createProgram();
  gl.attachShader(program, shader(gl.VERTEX_SHADER, "#version 300 es\nvoid main() { vec2 p = vec2(gl_VertexID % 2, gl_VertexID / 2) * 4.0 - 1.0; gl_Position = vec4(p, 0, 1); }"));
  gl.attachShader(program, shader(gl.FRAGMENT_SHADER, FRAGMENT));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const info = gl.getExtension("WEBGL_debug_renderer_info");
  return gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
}

function dataTexture(slot, width, rows) {
  const t = gl.createTexture();
  gl.activeTexture(gl.TEXTURE0 + slot);
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, width, rows.length, 0, gl.RGBA, gl.FLOAT, new Float32Array(rows.flat()));
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  return t;
}

/** Render `crop` (x, y, w, h in image pixels, y down) at `scale` and return summed linear RGBA floats. */
async function render(scene, camera, { samples, scale = 2, crop, fade, floor = true }) {
  const [cx, cy, cw, ch] = crop || [0, 0, camera.width, camera.height];
  const w = Math.round(cw * scale), h = Math.round(ch * scale);
  const textures = [
    dataTexture(0, 5, scene.prims.map((p) => [...p.at, p.type, ...p.half, p.r, ...p.q, ...p.mat.color, p.mat.rough, p.mat.metal || 0, p.mat.glow || 0, 0, 0])),
    dataTexture(1, 2, scene.groups),
  ];
  const image = gl.createTexture();
  gl.activeTexture(gl.TEXTURE2);
  gl.bindTexture(gl.TEXTURE_2D, image);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, w, h);
  target = target || gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, target);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, image, 0);
  gl.viewport(0, 0, w, h);
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE);
  const at = (name) => gl.getUniformLocation(program, name);
  gl.uniform1i(at("prims"), 0);
  gl.uniform1i(at("groups"), 1);
  gl.uniform1i(at("groupCount"), scene.groups.length);
  gl.uniform2f(at("full"), camera.width * scale, camera.height * scale);
  gl.uniform2f(at("corner"), cx * scale, (camera.height - cy - ch) * scale);
  for (const k of ["eye", "right", "up", "forward"]) gl.uniform3fv(at(k), camera[k]);
  for (const k of ["halfWidth", "focus", "aperture"]) gl.uniform1f(at(k), camera[k]);
  gl.uniform3fv(at("lightDir"), LIGHTS.flatMap((l) => unit(l.dir)));
  gl.uniform3fv(at("lightColor"), LIGHTS.flatMap((l) => l.color));
  gl.uniform2fv(at("lightSize"), LIGHTS.flatMap((l) => l.size));
  gl.uniform1i(at("ground"), floor ? 1 : 0);
  const f = fade || { at: [0, 0], inner: 1e6, outer: 2e6 };
  gl.uniform4f(at("fade"), ...f.at, f.inner, f.outer);
  gl.uniform2fv(at("fadeScale"), f.scale || [1, 1]);
  const one = new Float32Array(4);
  for (let i = 0; i < samples; i++) {
    gl.uniform1i(at("frame"), i);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (i % 8 === 7) {
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.FLOAT, one); // wait, so the driver never sees one long job
      await new Promise((k) => setTimeout(k));
    }
  }
  const out = new Float32Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.FLOAT, out);
  [...textures, image].forEach((t) => gl.deleteTexture(t));
  return { w, h, data: out.map((v) => v / samples) };
}
