# Renders

The 3D pictures on the profile are ray traced on the GPU, in a browser, with no 3D software.

| File | What it does |
| --- | --- |
| `tracer.js` | WebGL2 path tracer: beveled shapes and letters, soft studio lights, brushed metal, mesh and gloss |
| `scenes.js` | The models, and one scene per picture |
| `render.mjs` | Runs the scenes in Chrome and saves raw images |
| `develop.py` | Adds bloom and a film curve, then writes `images/` |

To change a scene, edit `scenes.js`, then:

```bash
npm install playwright
node scripts/render/render.mjs out 1 hero      # the last argument is optional: one scene
python scripts/render/develop.py out hero      # needs numpy and Pillow
python scripts/generate_svgs.py
```

Use a quality of `0.1` instead of `1` for a quick, noisy preview.
