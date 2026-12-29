// 生成占位图标（深色圆角底 + 金色挂锁），保证 Tauri 能打包。
// 旧版 assets/app.ico/app.png 是二进制，未随迁移进 GitHub；
// 若要换回原图标，把原图放回后改 tauri.conf.json 的 icon 列表即可，
// 或用 `npx tauri icon assets/app.png` 重新生成全套尺寸。
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const iconsDir = path.resolve(__dirname, "../src-tauri/icons");
fs.mkdirSync(iconsDir, { recursive: true });

function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    c ^= buf[i];
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  }
  return (c ^ 0xffffffff) >>> 0;
}

function pngChunk(type, data) {
  const typeBuf = Buffer.from(type, "ascii");
  const lenBuf = Buffer.alloc(4);
  lenBuf.writeUInt32BE(data.length, 0);
  const crcBuf = Buffer.alloc(4);
  crcBuf.writeUInt32BE(crc32(Buffer.concat([typeBuf, data])), 0);
  return Buffer.concat([lenBuf, typeBuf, data, crcBuf]);
}

function drawIconRGBA(size) {
  const buf = Buffer.alloc(size * size * 4);
  const r = size * 0.2;
  const insideRoundRect = (x, y, x0, y0, x1, y1, rad) => {
    const px = Math.max(x0 + rad, Math.min(x1 - rad, x));
    const py = Math.max(y0 + rad, Math.min(y1 - rad, y));
    return (x - px) ** 2 + (y - py) ** 2 <= rad * rad;
  };
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const idx = (y * size + x) * 4;
      const nx = (x + 0.5) / size;
      const ny = (y + 0.5) / size;
      if (!insideRoundRect(x + 0.5, y + 0.5, 0, 0, size, size, r)) continue;
      // 深蓝灰渐变底
      let cr = Math.round(30 + (15 - 30) * ny);
      let cg = Math.round(41 + (23 - 41) * ny);
      let cb = Math.round(59 + (42 - 59) * ny);
      // 锁梁（圆环上半）
      const dx = nx - 0.5;
      const dy = ny - 0.42;
      const dist = Math.hypot(dx, dy);
      if (ny < 0.46 && dist > 0.13 && dist < 0.2) {
        cr = 245; cg = 197; cb = 66;
      }
      // 锁身
      if (insideRoundRect(nx, ny, 0.26, 0.42, 0.74, 0.8, 0.06)) {
        cr = 245; cg = 197; cb = 66;
        // 钥匙孔
        const kd = Math.hypot(nx - 0.5, ny - 0.58);
        if (kd < 0.055 || (Math.abs(nx - 0.5) < 0.028 && ny > 0.58 && ny < 0.7)) {
          cr = 30; cg = 41; cb = 59;
        }
      }
      buf[idx] = cr;
      buf[idx + 1] = cg;
      buf[idx + 2] = cb;
      buf[idx + 3] = 255;
    }
  }
  return buf;
}

function makePng(size) {
  const rgba = drawIconRGBA(size);
  const raw = Buffer.alloc((size * 4 + 1) * size);
  for (let y = 0; y < size; y++) {
    raw[y * (size * 4 + 1)] = 0;
    rgba.copy(raw, y * (size * 4 + 1) + 1, y * size * 4, (y + 1) * size * 4);
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(size, 0);
  ihdr.writeUInt32BE(size, 4);
  ihdr[8] = 8;
  ihdr[9] = 6;
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    pngChunk("IHDR", ihdr),
    pngChunk("IDAT", zlib.deflateSync(raw, { level: 9 })),
    pngChunk("IEND", Buffer.alloc(0)),
  ]);
}

function makeIco(pngBuffers) {
  const count = pngBuffers.length;
  const header = Buffer.alloc(6);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(count, 4);
  const dir = Buffer.alloc(16 * count);
  let offset = 6 + 16 * count;
  pngBuffers.forEach(({ size, data }, i) => {
    const base = i * 16;
    dir[base] = size >= 256 ? 0 : size;
    dir[base + 1] = size >= 256 ? 0 : size;
    dir.writeUInt16LE(1, base + 4);
    dir.writeUInt16LE(32, base + 6);
    dir.writeUInt32LE(data.length, base + 8);
    dir.writeUInt32LE(offset, base + 12);
    offset += data.length;
  });
  return Buffer.concat([header, dir, ...pngBuffers.map((p) => p.data)]);
}

const sizes = [16, 32, 48, 128, 256];
const pngs = Object.fromEntries(sizes.map((s) => [s, makePng(s)]));
fs.writeFileSync(path.join(iconsDir, "32x32.png"), pngs[32]);
fs.writeFileSync(path.join(iconsDir, "128x128.png"), pngs[128]);
fs.writeFileSync(path.join(iconsDir, "128x128@2x.png"), pngs[256]);
fs.writeFileSync(path.join(iconsDir, "icon.png"), pngs[256]);
fs.writeFileSync(
  path.join(iconsDir, "icon.ico"),
  makeIco(sizes.filter((s) => s !== 128).map((s) => ({ size: s, data: pngs[s] })))
);
console.log("Icons generated in", iconsDir);
