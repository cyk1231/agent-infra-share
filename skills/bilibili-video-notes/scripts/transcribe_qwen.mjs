#!/usr/bin/env node
/**
 * Qwen3-ASR 0.6B (GGUF, transcribe.cpp) chunked transcription.
 *
 * Requires:
 *   - Node.js 22+ (system node is fine)
 *   - SpeakMore installed with the Qwen3-ASR 0.6B Q8_0 GGUF model
 *   - transcribe-cpp under SpeakMore's app/node_modules
 *
 * Usage:
 *   node transcribe_qwen.mjs audio.wav --out work/txt/BVxxxx
 *   node transcribe_qwen.mjs audio.wav --model path/to/Qwen3-ASR-0.6B-Q8_0.gguf --backend cpu
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const WINDOW = 29, HOP = 27, RATE = 16000;

function die(msg) {
  console.error(`ERROR: ${msg}`);
  process.exit(1);
}

function walk(root, predicate, depth = 0) {
  if (depth > 4 || !fs.existsSync(root)) return [];
  const out = [];
  for (const entry of fs.readdirSync(root, { withFileTypes: true })) {
    const p = path.join(root, entry.name);
    if (entry.isDirectory()) out.push(...walk(p, predicate, depth + 1));
    else if (predicate(p)) out.push(p);
  }
  return out;
}

function speakMoreRoots() {
  const roots = [];
  if (process.env.SPEAKMORE_HOME) roots.push(process.env.SPEAKMORE_HOME);
  roots.push('D:/speakmore/.speakmore');
  roots.push(path.join(os.homedir(), '.speakmore'));
  return [...new Set(roots.map((p) => path.resolve(p)))];
}

function findModel(explicit) {
  if (explicit) {
    if (!fs.existsSync(explicit)) die(`model not found: ${explicit}`);
    return explicit;
  }
  if (process.env.QWEN_ASR_GGUF && fs.existsSync(process.env.QWEN_ASR_GGUF)) {
    return process.env.QWEN_ASR_GGUF;
  }
  const roots = [
    ...speakMoreRoots().map((r) => path.join(r, 'models')),
    'D:/models/bilibili-video-notes',
    path.join(os.homedir(), '.cache', 'bilibili-video-notes', 'models'),
    path.resolve(process.cwd(), 'models'),
    path.resolve(process.cwd(), '.models'),
  ];
  const hits = [];
  for (const root of [...new Set(roots)]) {
    hits.push(...walk(root, (p) => /qwen3-asr.*\.gguf$/i.test(p)));
  }
  if (!hits.length) {
    die('Qwen3-ASR GGUF not found. Pass --model or set QWEN_ASR_GGUF.');
  }
  const score = (p) => {
    const s = path.basename(p).toLowerCase();
    const sizeTier = s.includes('1.7b') ? 0 : s.includes('0.6b') ? 1 : 2;
    const quantTier = s.includes('q8_0') ? 0 : s.includes('q6_k') ? 1 : s.includes('q4') ? 2 : 1;
    return [sizeTier, quantTier, -fs.statSync(p).size];
  };
  hits.sort((a, b) => {
    const sa = score(a), sb = score(b);
    for (let i = 0; i < sa.length; i++) if (sa[i] !== sb[i]) return sa[i] - sb[i];
    return 0;
  });
  return hits[0];
}

function findRuntime(explicit) {
  if (explicit) {
    if (!fs.existsSync(explicit)) die(`transcribe-cpp runtime not found: ${explicit}`);
    return explicit;
  }
  if (process.env.TRANSCRIBE_CPP_RUNTIME && fs.existsSync(process.env.TRANSCRIBE_CPP_RUNTIME)) {
    return process.env.TRANSCRIBE_CPP_RUNTIME;
  }
  for (const root of speakMoreRoots()) {
    const versions = path.join(root, 'versions');
    if (!fs.existsSync(versions)) continue;
    for (const entry of fs.readdirSync(versions, { withFileTypes: true })) {
      if (!entry.isDirectory()) continue;
      const p = path.join(versions, entry.name, 'app', 'node_modules', 'transcribe-cpp', 'dist', 'index.js');
      if (fs.existsSync(p)) return p;
    }
  }
  die('transcribe-cpp runtime not found. Pass --runtime or set TRANSCRIBE_CPP_RUNTIME.');
}

function readWav16(file) {
  const b = fs.readFileSync(file);
  if (b.length < 44 || b.toString('ascii', 0, 4) !== 'RIFF' || b.toString('ascii', 8, 12) !== 'WAVE') {
    die(`not a WAV file: ${file}`);
  }
  let off = 12, fmt = null, data = null;
  while (off + 8 <= b.length) {
    const id = b.toString('ascii', off, off + 4);
    const size = b.readUInt32LE(off + 4);
    const body = off + 8;
    if (id === 'fmt ' && body + 16 <= b.length) {
      fmt = {
        format: b.readUInt16LE(body),
        channels: b.readUInt16LE(body + 2),
        sampleRate: b.readUInt32LE(body + 4),
        bits: b.readUInt16LE(body + 14),
      };
    } else if (id === 'data') {
      data = b.subarray(body, Math.min(body + size, b.length));
      break;
    }
    off = body + size + (size % 2);
  }
  if (!fmt || !data) die(`missing fmt/data chunk: ${file}`);
  if (fmt.format !== 1 || fmt.bits !== 16 || fmt.channels !== 1 || fmt.sampleRate !== RATE) {
    die(`expected PCM16 mono ${RATE} Hz, got format=${fmt.format} bits=${fmt.bits} channels=${fmt.channels} rate=${fmt.sampleRate}. Run prepare_audio.py first.`);
  }
  const n = Math.floor(data.length / 2);
  const samples = new Float32Array(n);
  for (let i = 0; i < n; i++) samples[i] = data.readInt16LE(i * 2) / 32768;
  return samples;
}

const clean = (s) => s.replace(/[^\p{L}\p{N}]/gu, '').toLowerCase();

function dropCleanChars(text, n) {
  let count = 0;
  for (let i = 0; i < text.length; i++) {
    if (/[\p{L}\p{N}]/u.test(text[i])) count++;
    if (count >= n) return text.slice(i + 1);
  }
  return '';
}

function stitch(acc, text) {
  text = String(text || '').trim();
  if (!text) return acc;
  if (!acc) return text;
  const a = clean(acc).slice(-80), b = clean(text).slice(0, 80);
  // Longest common substring near the boundary. Handles Qwen emitting a few
  // extra characters after the true overlap before the cut.
  let best = { len: 0, aEnd: 0, bEnd: 0 };
  let prev = new Array(b.length + 1).fill(0);
  for (let i = 1; i <= a.length; i++) {
    const cur = new Array(b.length + 1).fill(0);
    for (let j = 1; j <= b.length; j++) {
      if (a[i - 1] === b[j - 1]) {
        cur[j] = prev[j - 1] + 1;
        if (cur[j] > best.len) best = { len: cur[j], aEnd: i, bEnd: j };
      }
    }
    prev = cur;
  }
  if (best.len >= 6 && best.aEnd >= a.length - 35 && best.bEnd <= 50) {
    const rest = dropCleanChars(text, best.bEnd).replace(/^[。，、；：？！\s]+/u, '');
    return acc.replace(/[。，、；：？！\s]+$/u, '') + rest;
  }
  // No overlap: join cleanly, avoiding punctuation collisions at the cut.
  return acc.replace(/[。，、；：？！\s]+$/u, '') + text.replace(/^[。，、；：？！\s]+/u, '');
}

function tidy(text) {
  return text
    .replace(/。，/gu, '，')
    .replace(/，。/gu, '。')
    .replace(/。{2,}/gu, '。')
    .replace(/？。/gu, '？')
    .replace(/。？/gu, '？')
    .replace(/，{2,}/gu, '，');
}

async function main() {
  const args = process.argv.slice(2);
  if (args.includes('--help') || args.includes('-h')) {
    console.log('usage: node transcribe_qwen.mjs audio.wav --out PREFIX [--model GGUF] [--runtime INDEX_JS] [--backend auto|cpu|vulkan] [--window 29] [--hop 27]');
    return;
  }
  const opts = { out: '', model: '', runtime: '', backend: process.env.BACKEND || 'auto', window: WINDOW, hop: HOP };
  let audio = '';
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === '--out') opts.out = args[++i];
    else if (a === '--model') opts.model = args[++i];
    else if (a === '--runtime') opts.runtime = args[++i];
    else if (a === '--backend') opts.backend = args[++i];
    else if (a === '--window') opts.window = Number(args[++i]);
    else if (a === '--hop') opts.hop = Number(args[++i]);
    else if (!audio) audio = a;
    else die(`unknown argument: ${a}`);
  }
  if (!audio) die('usage: node transcribe_qwen.mjs audio.wav --out PREFIX');
  if (!fs.existsSync(audio)) die(`audio not found: ${audio}`);

  const modelPath = findModel(opts.model);
  const runtimePath = findRuntime(opts.runtime);
  const samples = readWav16(audio);
  const total = samples.length / RATE;
  console.error(`AUDIO ${audio} duration=${total.toFixed(1)}s`);
  console.error(`MODEL ${modelPath}`);
  console.error(`RUNTIME ${runtimePath}`);

  const { TranscribeModel } = await import(pathToFileURL(runtimePath).href);
  const t0 = Date.now();
  const model = await TranscribeModel.load(modelPath, { backend: opts.backend });
  const session = model.createSession();
  const t1 = Date.now();
  console.error(`LOADED ${t1 - t0}ms backend=${opts.backend}`);

  let acc = '', index = 0, start = 0;
  const rows = [];
  while (start < total) {
    const end = Math.min(start + opts.window, total);
    const chunk = samples.subarray(Math.floor(start * RATE), Math.floor(end * RATE));
    const ts = Date.now();
    const result = await session.run(chunk, { timestamps: 'none' });
    const text = String(result.text || '').trim();
    const before = acc.length;
    acc = stitch(acc, text);
    rows.push({ index, start: +start.toFixed(2), end: +end.toFixed(2), text, added: acc.length - before, ms: Date.now() - ts });
    console.error(`CHUNK ${String(index).padStart(2, '0')} ${start.toFixed(1)}-${end.toFixed(1)}s +${acc.length - before} chars ${Date.now() - ts}ms`);
    if (end >= total) break;
    start += opts.hop;
    index++;
  }
  const t2 = Date.now();
  acc = tidy(acc);
  const out = path.resolve(opts.out || path.join(path.dirname(audio), path.basename(audio, path.extname(audio)) + '_qwen'));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out + '.txt', acc + '\n', 'utf8');
  fs.writeFileSync(out + '_chunks.jsonl', rows.map((r) => JSON.stringify(r)).join('\n') + '\n', 'utf8');
  console.log(JSON.stringify({
    engine: path.basename(modelPath).replace(/\.gguf$/i, ''), audio, duration_s: +total.toFixed(2), chunks: rows.length,
    chars: acc.length, load_ms: t1 - t0, transcribe_ms: t2 - t1, backend: opts.backend,
    text: out + '.txt', chunks_log: out + '_chunks.jsonl',
  }));
  session.dispose();
  model.dispose();
}

main().catch((e) => die(e?.stack || e?.message || String(e)));