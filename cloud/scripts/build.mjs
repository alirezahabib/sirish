import { mkdir, copyFile, readFile, writeFile } from 'node:fs/promises';
const root = new URL('../', import.meta.url);
await mkdir(new URL('dist/server/', root), { recursive: true });
await mkdir(new URL('dist/.openai/', root), { recursive: true });
let source = await readFile(new URL('worker/index.js', root), 'utf8');
source = source.replace('/* TOOL_SCHEMA */ []', await readFile(new URL('tool-schema.json', root), 'utf8'));
for (const [token, file] of [['__ICON_LIGHT__', 'assets/icon.png'], ['__ICON_DARK__', 'assets/icon-dark.png'], ['__COMPANION_ZIP__', 'assets/companion.zip']]) {
  source = source.replace(token, (await readFile(new URL(file, root))).toString('base64'));
}
await writeFile(new URL('dist/server/index.js', root), source);
await copyFile(new URL('.openai/hosting.json', root), new URL('dist/.openai/hosting.json', root));
console.log('Built Sites relay with icons and companion download.');
