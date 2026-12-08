// Single frames: test an animation with the frames that matter, in seconds, without rendering the whole video.
// Usage: node production/tools/frames.mjs <remotion-project> <Composition> --at 1.2,1.55,f40 --out <folder>
//        [--zone x0,y0,x1,y1] [--props '{"…":…}']
//
// The moments come from the scene's motion card: when something arrives, touches, stops, the one with the most
// movement and the end. Each one is saved as <folder>/t-<seconds>.png at full size (with --zone, only that bit, at
// double size). Look at them one by one; the whole video is rendered only once the frames are right.
// --zone coordinates are the video's (1080×1920). --at takes seconds (1.2) or frames (f40). The project is bundled once and the browser opens once.
import { pathToFileURL, fileURLToPath } from "node:url";
import { existsSync, mkdirSync, readFileSync, renameSync } from "node:fs";
import { join, resolve, relative } from "node:path";
import { spawnSync } from "node:child_process";

const args = process.argv.slice(2);
const option = (n) => (args.includes(n) ? args[args.indexOf(n) + 1] : null);
if (args.length < 2 || !option("--at") || !option("--out")) {
  console.log(readFileSync(fileURLToPath(import.meta.url), "utf8").split("\n").filter((l) => l.startsWith("//")).map((l) => l.slice(3)).join("\n"));
  process.exit(1);
}
const root = resolve(fileURLToPath(new URL("../..", import.meta.url)));
const project = resolve(args[0]);
const id = args[1];
const out = resolve(option("--out"));
const zone = option("--zone")?.split(",").map(Number);
const props = option("--props") ? JSON.parse(option("--props")) : {};
mkdirSync(out, { recursive: true });

const load = async (m) => {
  const dir = join(project, "node_modules", m);
  if (!existsSync(dir)) {
    console.error(`Can't find ${m} in ${relative(root, project)}. Run "npm install" there.`);
    process.exit(1);
  }
  const pkg = JSON.parse(readFileSync(join(dir, "package.json"), "utf8"));
  const e = pkg.exports?.["."] ?? pkg.exports ?? {};
  const pick = (x) => (typeof x === "string" ? x : x?.import?.default ?? x?.import ?? x?.require?.default ?? x?.require ?? x?.default ?? x?.node ?? null);
  const entry = pick(e) ?? pkg.module ?? pkg.main;
  return import(pathToFileURL(join(dir, typeof entry === "string" ? entry : entry.default)).href);
};

const from = process.cwd();
// Remotion looks for (and, if missing, downloads) its browser in the node_modules of the folder it runs in: it runs in
// the brand's project, which already has it. From the repo root it downloaded another 470 MB one to a .remotion/ folder off the map.
process.chdir(project);
const { bundle } = await load("@remotion/bundler");
const { selectComposition, renderStill, openBrowser } = await load("@remotion/renderer");
const t0 = Date.now();
const serveUrl = await bundle({ entryPoint: join(project, "src", "index.ts"), publicDir: join(project, "public") });
const browser = await openBrowser("chrome");
const comp = await selectComposition({ serveUrl, id, inputProps: props, puppeteerInstance: browser });
const moments = option("--at").split(",").map((s) => s.trim()).filter(Boolean).map((s) => {
  const f = s.startsWith("f") ? Number(s.slice(1)) : Math.round(Number(s) * comp.fps);
  return Math.max(0, Math.min(comp.durationInFrames - 1, f));
});
const done = [];
for (const f of moments) {
  const name = `t-${(f / comp.fps).toFixed(2)}.png`;
  const file = join(out, name);
  await renderStill({ composition: comp, serveUrl, output: file, frame: f, inputProps: props, puppeteerInstance: browser, overwrite: true });
  if (zone) {
    const [x0, y0, x1, y1] = zone;
    const tmp = file.replace(/\.png$/, "-zone.png");
    const r = spawnSync("ffmpeg", ["-v", "error", "-y", "-i", file, "-vf", `crop=${x1 - x0}:${y1 - y0}:${x0}:${y0},scale=iw*2:ih*2:flags=neighbor`, tmp]);
    if (r.status !== 0 || !existsSync(tmp)) console.error(`Couldn't crop ${name}: ${r.stderr}`);
    else renameSync(tmp, file);
  }
  const rel = relative(from, file);
  done.push(`${rel.startsWith("..") ? file : rel} (frame ${f})`);
}
await browser.close({ silent: true });
console.log(`${done.length} frame(s) of ${id} in ${((Date.now() - t0) / 1000).toFixed(0)} s${zone ? `, only the zone ${zone.join(",")} at double size` : ""}:`);
for (const d of done) console.log(`  ${d}`);
console.log("Look at each one at full size with its moment's question (does it touch right? does it show what it shouldn't? does it follow the surface?).");
