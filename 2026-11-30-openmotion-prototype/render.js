import puppeteer from 'puppeteer-core';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.join(__dirname, 'media');
fs.mkdirSync(OUT_DIR, { recursive: true });

const HTML = fs.readFileSync(path.join(__dirname, 'prototype.html'), 'utf8');
const gsapCode = fs.readFileSync(path.join(__dirname, 'vendor/gsap-3.14.2/dist/gsap.min.js'), 'utf8');
const htmlWithGsap = HTML.replace('<script src="./vendor/gsap-3.14.2/dist/gsap.min.js"></script>', `<script>${gsapCode}</script>`);

async function main() {
  const browser = await puppeteer.launch({
    executablePath: '/usr/bin/chromium',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--window-size=1920,1080'],
    headless: 'new',
    defaultViewport: { width: 1920, height: 1080 }
  });
  const page = await browser.newPage();
  await page.setContent(htmlWithGsap, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.tl && window.total);
  const total = await page.evaluate(() => window.total);
  console.log('Timeline duration:', total);

  const FPS = 15;
  const frames = Math.ceil(total * FPS);
  console.log(`Capturing ${frames} frames at ${FPS} fps`);

  for (let i = 0; i < frames; i++) {
    const progress = i / (frames - 1);
    await page.evaluate((p) => window.tl.progress(p), progress);
    const buf = await page.screenshot({ type: 'png' });
    const fname = path.join(OUT_DIR, `frame_${String(i).padStart(4, '0')}.png`);
    fs.writeFileSync(fname, buf);
    if (i % 5 === 0) console.log(`Frame ${i}/${frames}`);
  }

  await browser.close();
  console.log('Done. Frames in', OUT_DIR);
}

main().catch(err => { console.error(err); process.exit(1); });
