import assert from "node:assert/strict";
import test from "node:test";

import {alignPackets, examplePacket, stringifyRecording} from "../src/core.mjs";
import {toPolicyEnvelope} from "../src/packet-policy-bridge.mjs";
import {evaluate} from "../src/compat-policy.mjs";
import {discardTemporaryReport, prepareAlignedReport} from "../src/report-export.mjs";

function exampleReport() {
  const source = examplePacket();
  source.dataset["checks"] = JSON.parse('{"__proto__":{"array":[1,null]},"–":"🏃"}');
  source.streams[3].values[0] = -0;
  const sourcePackets = [source];
  const mapping = toPolicyEnvelope(sourcePackets);
  return {application: "NeuroTranslator", operation: "declared-clock alignment, not learned translation",
    example: true, sourcePackets,
    alignment: alignPackets(sourcePackets, {method: "linear", stepSeconds: 0.02, maxGapSeconds: 1}),
    metadataCheck: {mapping, report: mapping.policyInput ? evaluate(mapping.policyInput) : null}};
}

function fakeStorage({failWrite = false, failOpen = false, cancelWith} = {}) {
  const files = new Map();
  const operations = [];
  const storage = {
    async getDirectory() {
      operations.push("open");
      if (failOpen) throw new DOMException("No storage", "QuotaExceededError");
      return {
        async getDirectoryHandle(name) {
          assert.equal(name, "neurotranslator-exports");
          return {
            async getFileHandle(filename) {
              assert.match(filename, /^[0-9a-f-]+\.json\.gz$/);
              const chunks = [];
              files.set(filename, chunks);
              return {
                async createWritable() {
                  return new WritableStream({
                    write(chunk) {
                      if (failWrite) throw new DOMException("No space", "QuotaExceededError");
                      chunks.push(chunk);
                      cancelWith?.abort();
                    },
                  });
                },
                async getFile() { return new Blob(chunks); },
              };
            },
            async removeEntry(filename) {
              if (!files.delete(filename)) throw new DOMException("No temporary file", "NotFoundError");
            },
          };
        },
      };
    },
  };
  return {files, operations, storage};
}

async function unzip(blob) {
  return new Response(blob.stream().pipeThrough(new DecompressionStream("gzip"))).text();
}

test("ordinary aligned report preserves exact legacy JSON with metadata", async () => {
  const report = exampleReport();
  const testStorage = fakeStorage();
  const result = await prepareAlignedReport(report, {storage: testStorage.storage});
  assert.equal(result.name, "neurotranslator-aligned.json");
  assert.equal(await result.blob.text(), stringifyRecording(report, 2));
  assert.match(await result.blob.text(), /"metadataCheck":/);
  assert.equal(testStorage.operations.length, 0);
});

test("gzip retains the full report when the plain-size limit is exceeded", async () => {
  const report = exampleReport();
  const result = await prepareAlignedReport(report, {limits: {plain: 10, compressed: 1 << 20}});
  assert.equal(result.name, "neurotranslator-aligned.json.gz");
  assert.equal(await unzip(result.blob), stringifyRecording(report, 2));
  assert.equal(result.discard, undefined);
});

test("oversize report stages a local file or reports unavailable storage", async () => {
  const report = exampleReport();
  const limits = {plain: 10, compressed: 10, temporary: 1 << 20};
  assert.equal(await prepareAlignedReport(report, {limits}), null);
  const testStorage = fakeStorage();
  let remembered;
  const result = await prepareAlignedReport(report, {limits, storage: testStorage.storage,
    rememberTemporary(name) { remembered = name; }});
  assert.equal(testStorage.files.size, 1);
  assert.ok(testStorage.files.has(remembered));
  assert.equal(await unzip(result.blob), stringifyRecording(report, 2));
  await assert.rejects(() => discardTemporaryReport(testStorage.storage, "../unrelated"), TypeError);
  await discardTemporaryReport(testStorage.storage, remembered); // Recover by exact saved name.
  assert.equal(testStorage.files.size, 0);
  await result.discard();
  assert.equal(remembered, null);
});

test("temporary export removes a partial file after write failures, size limits and cancellation", async () => {
  const report = exampleReport();
  for (const variant of ["write", "open", "limit", "abort"]) {
    const controller = new AbortController();
    const testStorage = fakeStorage({
      failWrite: variant === "write",
      failOpen: variant === "open",
      cancelWith: variant === "abort" ? controller : undefined,
    });
    const limits = {plain: 10, compressed: 10, temporary: variant === "limit" ? 50 : 1 << 20};
    await assert.rejects(() => prepareAlignedReport(report, {limits, storage: testStorage.storage,
      signal: controller.signal}));
    assert.equal(testStorage.files.size, 0);
  }
});
