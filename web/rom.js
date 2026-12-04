/* Local ZIP reader for the pinned World Rev B set. ROM bytes never leave the browser. */
async function prepareRom(buffer, manifest) {
  const bytes = new Uint8Array(buffer),
    view = new DataView(buffer);
  const u16 = (p) => view.getUint16(p, true),
    u32 = (p) => view.getUint32(p, true);
  if (bytes.length > 100 * 1024 * 1024 || bytes.length < 22)
    throw Error("Invalid ZIP size.");
  let eocd = -1;
  for (let p = bytes.length - 22; p >= Math.max(0, bytes.length - 65557); --p) {
    if (u32(p) === 0x06054b50 && p + 22 + u16(p + 20) === bytes.length) {
      eocd = p;
      break;
    }
  }
  if (eocd < 0 || u16(eocd + 4) || u16(eocd + 6))
    throw Error("Unsupported or invalid ZIP archive.");
  const entries = u16(eocd + 10),
    directory = u32(eocd + 16),
    directorySize = u32(eocd + 12);
  if (entries !== u16(eocd + 8) || directory + directorySize > eocd)
    throw Error("Invalid ZIP directory.");
  let p = directory;
  const members = new Map();
  for (let i = 0; i < entries; ++i) {
    if (p + 46 > directory + directorySize || u32(p) !== 0x02014b50)
      throw Error("Invalid ZIP entry.");
    const flags = u16(p + 8),
      method = u16(p + 10),
      packed = u32(p + 20),
      size = u32(p + 24);
    const nameLen = u16(p + 28),
      extraLen = u16(p + 30),
      commentLen = u16(p + 32),
      offset = u32(p + 42);
    const end = p + 46 + nameLen + extraLen + commentLen;
    if (end > directory + directorySize) throw Error("Truncated ZIP entry.");
    const path = new TextDecoder().decode(
      bytes.subarray(p + 46, p + 46 + nameLen),
    );
    const name = path.replaceAll("\\", "/").split("/").pop();
    if (Object.hasOwn(manifest.chips, name)) {
      if (members.has(name)) throw Error(`Duplicate ROM: ${name}`);
      if (
        flags & 1 ||
        ![0, 8].includes(method) ||
        size !== manifest.chips[name].size ||
        packed > bytes.length
      )
        throw Error(`Unsupported or incorrectly sized ROM: ${name}`);
      members.set(name, { method, packed, size, offset });
    }
    p = end;
  }
  const regions = Object.fromEntries(
    ["v60", "tiles", "sprites"].map((name) => [
      name,
      new Uint8Array(manifest.regions[name]),
    ]),
  );
  for (const [name, spec] of Object.entries(manifest.chips)) {
    const member = members.get(name);
    if (!member) throw Error(`Missing ROM: ${name}`);
    const o = member.offset;
    if (o + 30 > directory || u32(o) !== 0x04034b50)
      throw Error(`Invalid local ZIP header: ${name}`);
    const start = o + 30 + u16(o + 26) + u16(o + 28),
      end = start + member.packed;
    if (end > directory) throw Error(`Truncated ROM: ${name}`);
    let data = bytes.slice(start, end);
    if (member.method === 8) {
      try {
        const stream = new Blob([data])
          .stream()
          .pipeThrough(new DecompressionStream("deflate-raw"));
        const reader = stream.getReader(),
          decoded = new Uint8Array(member.size);
        let length = 0;
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          if (length + value.length > decoded.length) {
            await reader.cancel();
            throw Error("Decompressed ROM exceeds expected size.");
          }
          decoded.set(value, length);
          length += value.length;
        }
        if (length !== decoded.length)
          throw Error("Decompressed ROM has the wrong size.");
        data = decoded;
      } catch (e) {
        throw Error(
          `Cannot decompress ${name}. A browser with deflate-raw support is required.`,
        );
      }
    }
    if (data.length !== member.size) throw Error(`Invalid ROM size: ${name}`);
    const hash = Array.from(
      new Uint8Array(await crypto.subtle.digest("SHA-1", data)),
      (b) => b.toString(16).padStart(2, "0"),
    ).join("");
    if (hash !== spec.sha1) throw Error(`ROM hash mismatch: ${name}`);
    const output = regions[spec.region];
    if (output) {
      const span = (data.length / spec.group) * spec.stride;
      for (let r = 0; r < spec.repeats; ++r) {
        let base = spec.offset + r * span;
        if (
          data.length % spec.group ||
          base + (data.length / spec.group - 1) * spec.stride + spec.group >
            output.length
        )
          throw Error(`Invalid ROM mapping: ${name}`);
        for (let j = 0; j < data.length; ++j)
          output[
            base + Math.floor(j / spec.group) * spec.stride + (j % spec.group)
          ] = data[j];
      }
    }
  }
  return regions;
}
if (typeof module !== "undefined") module.exports = { prepareRom };
