// Prints the data-visualisation colours (channels, series) of every appearance as hex, for the palette validator.
import { launch, open } from './app.mjs';
const b = await launch();
for (const theme of ['micei', 'graphite', 'contrast']) for (const mode of ['light', 'dark']) {
  const p = await open(b, { dark: mode === 'dark' });
  await p.evaluate(([t, m]) => { localStorage.setItem('micei_theme', t); localStorage.setItem('micei_mode', m); }, [theme, mode]); await p.reload(); await p.waitForTimeout(500);
  const out = await p.evaluate(() => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    const hex = (v) => { const e = document.createElement('i'); e.style.color = `var(${v})`; document.body.append(e); c.fillStyle = getComputedStyle(e).color; e.remove(); c.fillRect(0, 0, 1, 1); const d = c.getImageData(0, 0, 1, 1).data; return '#' + [...d].slice(0, 3).map((x) => x.toString(16).padStart(2, '0')).join(''); };
    return { ch: ['--ch-whatsapp', '--ch-webchat', '--ch-voice', '--ch-sms', '--ch-email'].map(hex), ai_staff_wait: ['--c-ai', '--c-staff', '--c-wait'].map(hex), surface: hex('--surface') }; });
  console.log('PAL', theme, mode, JSON.stringify(out)); await p.context().close();
}
await b.close();
