// Kullanım: node onizleme.mjs <props.json> <cikti_klasoru> <kare1,kare2,...>
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';

const [propsYol, cikti, kareler] = process.argv.slice(2);
const inputProps = JSON.parse(fs.readFileSync(propsYol, 'utf8'));
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts'), publicDir: path.resolve('public')});
const ortak = {serveUrl, inputProps, browserExecutable: process.env.REMOTION_BROWSER || null,
  chromiumOptions: {gl: process.env.REMOTION_GL || 'angle'}};
const composition = await selectComposition({...ortak, id: 'Video'});
fs.mkdirSync(cikti, {recursive: true});
for (const k of kareler.split(',').map(Number)) {
  await renderStill({...ortak, composition, frame: k, output: path.join(cikti, `${String(k).padStart(5, '0')}.png`), scale: 0.4});
  console.log('kare', k);
}
