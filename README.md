# codemap-adapters

Language adapters for [Codemap](https://github.com/sameera207/codemap). An adapter tells Codemap what a
project's code refers to, as JSON. Codemap compares that with the project's architecture map.

| Adapter | Language | Built on | Needs |
|---|---|---|---|
| [`node`](node/README.md) | JavaScript, TypeScript | TypeScript compiler API | Node 20+ |
| [`python`](python/README.md) | Python | `ast`, Python's own parser | Python 3.9+ |
| [`ruby`](ruby/README.md) | Ruby, Rails | Prism | Ruby 3.0+ with prism 1.0+ |

## Install

List the adapters a project uses in its `.codemap/config.yaml`, then install them:

```yaml
adapters:
  - node@^0.1
  - python@^0.1
  - ruby@^0.1
```

```sh
codemap adapters install
```

They go into `~/.codemap/adapters/`, shared by every project on the machine.

## Adding an adapter

Adapters are thin: run a dependency tool the language already has, and convert what it reports. They never judge
the code; Codemap does that. The tool is installed by the user in their project, not bundled here.

1. Create `<name>/` with a `package.json`, whatever language the adapter is written in. `version` is the
   adapter's version, `bin` its executable (`bin/codemap-adapter-<name>` or `adapter.mjs`), and `adapter` maps files
   here to where they go in the package.
2. Answer `describe` and `edges`, and `signatures` if you can. The format is in Codemap's
   [contract](https://github.com/sameera207/codemap/tree/main/packages/contract).
3. Add a small sample project and an `expected.json`, and run the conformance suite in its `test` script:
   `codemap-conformance test/expected.json -- <adapter command>`.
4. Add the folder to `pnpm-workspace.yaml`, its toolchain to `.github/workflows/ci.yml`, and a row above.

The contract package is in `vendor/`, packed from the Codemap repo.

## Develop

```sh
pnpm install
pnpm build
pnpm test
pnpm run package          # out/codemap-adapter-<name>-<version>.tgz
pnpm release <name>       # publish the version in <name>/package.json, and add it to index.json
```

Each adapter has its own version. Bump it in `<name>/package.json` and wherever `describe` reads it from;
packaging fails if they differ.
