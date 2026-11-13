import {cpSync, mkdirSync, readFileSync, readdirSync, writeFileSync} from "node:fs";
import {join} from "node:path";

const lock = JSON.parse(readFileSync("package-lock.json", "utf8"));
mkdirSync("dist/assets", {recursive: true});
cpSync("node_modules/@mlightcad/cad-simple-viewer/dist/mtext-renderer-worker.js",
  "dist/assets/mtext-renderer-worker.js");
const notices = [readFileSync("MLightCAD-LICENSE.txt", "utf8")];
for (const [path, dependency] of Object.entries(lock.packages)) {
  if (!path || dependency.dev) continue;
  if (!/^(MIT|ISC|Apache-2\.0|BSD-[23]-Clause|0BSD)$/.test(dependency.license ?? "")) {
    throw new Error("Unreviewed runtime license: " + path + " " + dependency.license);
  }
  const license = readdirSync(path).filter(name => /^(licen[cs]e|copying|notice)([.-]|$)/i.test(name));
  notices.push(path + "@" + dependency.version + " " + dependency.license,
    ...license.map(name => readFileSync(join(path, name), "utf8")));
}
writeFileSync("dist/NOTICE.txt", notices.join("\n\n"));
