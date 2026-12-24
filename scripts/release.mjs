#!/usr/bin/env node
// Release one adapter: `pnpm release <name> [--dry-run] [--yes]`, for the version in its package.json.
//   1. checks you're on a clean main that matches origin, and that this version isn't released yet
//   2. builds, runs every test and packages the adapter
//   3. publishes the GitHub release <name>-v<version>
//   4. adds it to index.json, which `codemap adapters install` reads, and pushes that
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { createInterface } from "node:readline/promises";
import { fileURLToPath } from "node:url";
import { adapterNames, packageAdapter } from "./package.mjs";

const REPO = "sameera207/codemap-adapters";
const repo = join(dirname(fileURLToPath(import.meta.url)), "..");
const flags = process.argv.slice(2).filter((a) => a.startsWith("-"));
const [name] = process.argv.slice(2).filter((a) => !a.startsWith("-"));
const sh = (cmd, args) => execFileSync(cmd, args, { cwd: repo, encoding: "utf8" }).trim();
const run = (cmd, args) => execFileSync(cmd, args, { cwd: repo, stdio: "inherit" });
const fail = (msg) => {
  console.error(`release: ${msg}`);
  process.exit(1);
};

const unknown = flags.find((f) => !["--dry-run", "--yes"].includes(f));
if (unknown) fail(`unknown option ${unknown}`);
if (!adapterNames().includes(name)) fail(`usage: pnpm release <${adapterNames().join("|")}> [--dry-run] [--yes]`);
if (sh("git", ["rev-parse", "--abbrev-ref", "HEAD"]) !== "main") fail("releases are cut from main");
if (sh("git", ["status", "--porcelain"])) fail("the working tree has uncommitted changes");
run("git", ["fetch", "--quiet", "origin", "main", "--tags"]);
if (sh("git", ["rev-parse", "HEAD"]) !== sh("git", ["rev-parse", "origin/main"])) fail("main and origin/main differ; pull or push first");

const indexFile = join(repo, "index.json");
const index = JSON.parse(readFileSync(indexFile, "utf8"));
const { version } = JSON.parse(readFileSync(join(repo, name, "package.json"), "utf8"));
const tag = `${name}-v${version}`;
if (index.adapters[name]?.[version] || sh("git", ["tag", "--list", tag])) fail(`${tag} is already released; bump the version`);

run("pnpm", ["build"]);
run("pnpm", ["test"]);
const pkg = packageAdapter(name);
console.log(`\npackaged ${pkg.file} (${pkg.sha256})`);
if (flags.includes("--dry-run")) process.exit(0);
if (!flags.includes("--yes")) {
  const rl = createInterface({ input: process.stdin, output: process.stdout });
  const answer = await rl.question(`Publish ${tag}? [y/N] `);
  rl.close();
  if (!/^y(es)?$/i.test(answer.trim())) fail("cancelled");
}

run("gh", ["release", "create", tag, pkg.path, "--repo", REPO, "--target", sh("git", ["rev-parse", "HEAD"]), "--title", `${name} ${version}`, "--generate-notes"]);
index.adapters[name] = {
  ...index.adapters[name],
  [version]: { url: `https://github.com/${REPO}/releases/download/${tag}/${pkg.file}`, sha256: pkg.sha256, contract: pkg.contract },
};
writeFileSync(indexFile, `${JSON.stringify(index, null, 2)}\n`);
run("git", ["add", "index.json"]);
run("git", ["commit", "--quiet", "-m", `Release ${tag}`]);
run("git", ["push", "--quiet", "origin", "main"]);
console.log(`\nReleased ${tag}. \`codemap adapters install\` can take up to 5 minutes to see it.`);
