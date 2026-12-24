#!/usr/bin/env node
// Package adapters as `codemap adapters install` expects them: `node scripts/package.mjs [name...]` (after a build).
// Writes out/codemap-adapter-<name>-<version>.tgz, an npm-shaped tarball with the files listed under "adapter" in
// <name>/package.json, and checks that the unpacked adapter runs and reports the same version.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const repo = join(dirname(fileURLToPath(import.meta.url)), "..");
const manifest = (name) => JSON.parse(readFileSync(join(repo, name, "package.json"), "utf8"));

export const adapterNames = () =>
  readdirSync(repo).filter((d) => d !== "node_modules" && existsSync(join(repo, d, "package.json")) && manifest(d).adapter);

export function packageAdapter(name) {
  const m = manifest(name);
  const out = join(repo, "out");
  mkdirSync(out, { recursive: true });
  const stage = mkdtempSync(join(tmpdir(), "codemap-adapter-"));
  try {
    const pkg = join(stage, "package");
    for (const [from, to] of Object.entries(m.adapter)) cpSync(join(repo, name, from), join(pkg, to), { recursive: true, filter: (f) => !f.endsWith("__pycache__") });
    cpSync(join(repo, name, "README.md"), join(pkg, "README.md"));
    cpSync(join(repo, "LICENSE"), join(pkg, "LICENSE"));
    const { version, description, type, bin } = m;
    writeFileSync(join(pkg, "package.json"), `${JSON.stringify({ name: m.name, version, description, license: "MIT", type, bin }, null, 2)}\n`);

    const entry = join(pkg, Object.values(bin)[0]);
    const [cmd, args] = /\.m?js$/.test(entry) ? [process.execPath, [entry]] : [entry, []];
    const described = JSON.parse(execFileSync(cmd, [...args, "describe"], { cwd: stage, encoding: "utf8" }));
    if (described.version !== version) throw new Error(`${name}: package.json is ${version}, but describe says ${described.version}`);

    const file = `${m.name}-${version}.tgz`;
    execFileSync("tar", ["-czf", join(out, file), "-C", stage, "package"], { env: { ...process.env, COPYFILE_DISABLE: "1" } });
    const sha256 = createHash("sha256").update(readFileSync(join(out, file))).digest("hex");
    return { name, version, file, path: join(out, file), sha256, contract: described.contract };
  } finally {
    rmSync(stage, { recursive: true, force: true });
  }
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const names = process.argv.slice(2);
  for (const name of names.length ? names : adapterNames()) {
    const p = packageAdapter(name);
    console.log(`${p.file}  ${p.sha256}`);
  }
}
