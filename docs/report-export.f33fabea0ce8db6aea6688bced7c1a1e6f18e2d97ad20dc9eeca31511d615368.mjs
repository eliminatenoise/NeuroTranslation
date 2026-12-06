/** Serialize the recording report's JSON values without a single large string.
 * The report uses plain objects and arrays built from parsed data. */
function* jsonFragments(value, depth) {
  if (Object.is(value, -0)) {
    yield "-0";
    return;
  }
  if (value === null || typeof value !== "object") {
    yield JSON.stringify(value) ?? "null";
    return;
  }

  const array = Array.isArray(value);
  const pad = "  ".repeat(depth);
  const indent = pad + "  ";
  yield array ? "[" : "{";
  let separator = "\n";
  if (array) {
    for (let index = 0; index < value.length; index += 1) {
      yield separator + indent;
      yield* jsonFragments(value[index], depth + 1);
      separator = ",\n";
    }
  } else {
    for (const key of Object.keys(value)) {
      const child = value[key];
      if (child === undefined || typeof child === "function" || typeof child === "symbol") continue;
      yield separator + indent + JSON.stringify(key) + ": ";
      yield* jsonFragments(child, depth + 1);
      separator = ",\n";
    }
  }
  if (separator !== "\n") yield "\n" + pad;
  yield array ? "]" : "}";
}

function* encodeReport(value) {
  const encoder = new TextEncoder();
  let pending = "";
  for (const fragment of jsonFragments(value, 0)) {
    if (pending.length && pending.length + fragment.length >= 65536) {
      yield encoder.encode(pending);
      pending = "";
    }
    if (fragment.length >= 65536) yield encoder.encode(fragment);
    else pending += fragment;
  }
  if (pending.length) yield encoder.encode(pending);
}

export function reportStream(value) {
  const chunks = encodeReport(value);
  return new ReadableStream({
    pull(controller) {
      const {done, value: chunk} = chunks.next();
      if (done) controller.close();
      else controller.enqueue(chunk);
    },
    cancel() {
      chunks.return();
    },
  });
}

export function compressReport(value) {
  return reportStream(value).pipeThrough(new CompressionStream("gzip"));
}

const DEFAULT_LIMITS = Object.freeze({
  plain: 8 * 1024 ** 2,
  compressed: 16 * 1024 ** 2,
  temporary: 384 * 1024 ** 2,
});
const JSON_NAME = "neurotranslator-aligned.json";
const GZIP_NAME = JSON_NAME + ".gz";
const TEMP_DIRECTORY = "neurotranslator-exports";
const TEMP_NAME = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\.json\.gz$/;

async function boundedBlob(stream, maxBytes, type, signal) {
  const reader = stream.getReader();
  const parts = [];
  let bytes = 0;
  try {
    while (true) {
      signal?.throwIfAborted();
      const {done, value} = await reader.read();
      signal?.throwIfAborted();
      if (done) return new Blob(parts, {type});
      bytes += value.byteLength;
      if (bytes > maxBytes) return null;
      parts.push(value);
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export async function discardTemporaryReport(storage, name) {
  if (!TEMP_NAME.test(name)) throw new TypeError("Invalid prepared report name.");
  try {
    const root = await storage.getDirectory();
    const directory = await root.getDirectoryHandle(TEMP_DIRECTORY);
    await directory.removeEntry(name);
  } catch (error) {
    if (error.name !== "NotFoundError") throw error;
  }
}

async function temporaryReport(report, storage, maxBytes, signal, rememberTemporary) {
  const root = await storage.getDirectory();
  signal?.throwIfAborted();
  const directory = await root.getDirectoryHandle(TEMP_DIRECTORY, {create: true});
  signal?.throwIfAborted();
  const name = globalThis.crypto.randomUUID() + ".json.gz";
  rememberTemporary?.(name);
  async function discard() {
    await discardTemporaryReport(storage, name);
    rememberTemporary?.(null);
  }

  try {
    const file = await directory.getFileHandle(name, {create: true});
    let bytes = 0;
    const sizeLimit = new TransformStream({
      transform(chunk, controller) {
        bytes += chunk.byteLength;
        if (bytes > maxBytes) throw new RangeError("Temporary report exceeds the export limit.");
        controller.enqueue(chunk);
      },
    });
    await compressReport(report).pipeThrough(sizeLimit).pipeTo(await file.createWritable(), {signal});
    signal?.throwIfAborted();
    return {blob: await file.getFile(), name: GZIP_NAME, discard};
  } catch (error) {
    await discard();
    throw error;
  }
}

/** Preserve the ordinary JSON download. Prepare gzip only if it does not fit. */
export async function prepareAlignedReport(report, {
  signal,
  storage,
  limits = DEFAULT_LIMITS,
  rememberTemporary,
} = {}) {
  const plain = await boundedBlob(reportStream(report), limits.plain, "application/json", signal);
  if (plain) return {blob: plain, name: JSON_NAME};
  if (typeof CompressionStream !== "function") return null;

  const compressed = await boundedBlob(compressReport(report), limits.compressed, "application/gzip", signal);
  if (compressed) return {blob: compressed, name: GZIP_NAME};
  if (!storage?.getDirectory || typeof globalThis.crypto?.randomUUID !== "function") return null;
  return temporaryReport(report, storage, limits.temporary, signal, rememberTemporary);
}
