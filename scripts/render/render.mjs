// Renders the scenes to raw float images: node render.mjs <out dir> <quality 0..1> [scene ...]
// Then run develop.py on the same folder. Needs Playwright and Chrome with a GPU.
import { chromium } from "playwright";
import { mkdirSync, writeFileSync } from "fs";
import { pathToFileURL, fileURLToPath } from "url";
import path from "path";

const [out, quality = "1", ...only] = process.argv.slice(2);
const here = path.dirname(fileURLToPath(import.meta.url));
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--force_high_performance_gpu", "--enable-gpu"] });
const page = await browser.newPage();
page.on("console", (m) => console.log(m.text()));
page.on("pageerror", (e) => console.log("ERROR", e.message));
await page.goto(pathToFileURL(path.join(process.env.RENDER_SRC || here, "render.html")).href);
console.log("GPU:", await page.evaluate("setup()"));
const names = only.length ? only : await page.evaluate("Object.keys(SCENES)");

for (const name of names) {
  const started = Date.now();
  const save = async (file, code) => {
    const { w, h, b64 } = await page.evaluate(code);
    writeFileSync(path.join(out, `${file}-${w}x${h}.f32`), Buffer.from(b64, "base64"));
  };
  const shot = (extra) => `(async () => {
    const v = window.view, r = await render(v.build(${extra.t}), v.camera, { samples: Math.max(8, Math.round(${extra.samples} * ${quality})),
      scale: ${extra.scale || "v.scale || 2"}, crop: ${JSON.stringify(extra.crop || null)}, fade: v.fade, floor: v.floor !== false });
    const bytes = new Uint8Array(r.data.buffer); let s = "";
    for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
    return { w: r.w, h: r.h, b64: btoa(s) };
  })()`;
  const info = await page.evaluate((n) => {
    const v = (window.view = SCENES[n]());
    const marks = Object.fromEntries(Object.entries(v.build(0).marks).map(([k, p]) => [k, v.camera.project(p).map((c) => +c.toFixed(1))]));
    return { width: v.camera.width, height: v.camera.height, marks, clips: v.clips };
  }, name);
  writeFileSync(path.join(out, `${name}.json`), JSON.stringify(info));
  await save(name, shot({ t: 0, samples: 3600 }));
  for (const clip of process.env.STILL ? [] : info.clips) {
    for (let i = 0; i < clip.frames; i++) {
      const t = clip.loop ? i / clip.frames : i / (clip.frames - 1);
      await save(`${name}.${clip.name}.${String(i).padStart(2, "0")}`, shot({ t, samples: 900, crop: clip.crop }));
    }
  }
  console.log(name, `${((Date.now() - started) / 1000).toFixed(1)}s`);
}
await browser.close();
