// The adapter against Codemap's conformance suite: its exact output for test/fixtures/shop.
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { readExpected, runConformance } from "@codemap/contract/conformance";

const path = (p: string) => fileURLToPath(new URL(p, import.meta.url));
const { root, expected } = readExpected(path("expected.json"));

describe("adapter contract", () => {
  it.each(runConformance([path("../bin/codemap-adapter-python")], root, expected))("$name", ({ problems }) => {
    expect(problems).toEqual([]);
  });
});
