// Writes ui/public/licenses.txt: the licences of everything that is inside the app. The settings
// window shows it under About › LICENCES, so it is in the installer and in the portable EXE.
//
//   cd ui && npm ci && cd .. && node scripts/licenses.mjs
//
// The Star Citizen Developer Terms, and MIT, BSD, OFL and Apache-2.0, ask for their text in every
// copy of the app. The build workflow runs this script before it builds the app; the file is not
// in the repository. Fails when a package has no licence text, so none can be missing unnoticed.

import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const TARGET = 'x86_64-pc-windows-msvc';
const SDK = 'https://github.com/cig-oss/starcitizen-sdk';
// Packages of ui/package.json that are in the app although they are listed under devDependencies.
const BUNDLED_DEV = ['svelte'];
const LICENSE_FILE = /^(LICEN[CS]E|COPYING|COPYRIGHT|NOTICE|UNLICENSE)([-._].*)?$/i;

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const text = (path) => readFileSync(path, 'utf8').replace(/\r\n/g, '\n').trim();
const json = (path) => JSON.parse(readFileSync(path, 'utf8'));
const licenseFiles = (dir) => readdirSync(dir).filter((name) => LICENSE_FILE.test(name)).sort();

/** The crates that are linked into the Windows app: normal dependencies only. */
function crates() {
  const metadata = JSON.parse(execFileSync(
    'cargo', ['metadata', '--format-version', '1', '--locked', '--filter-platform', TARGET],
    { cwd: root, encoding: 'utf8', maxBuffer: 256 * 1024 * 1024 },
  ));
  const packages = new Map(metadata.packages.map((p) => [p.id, p]));
  const nodes = new Map(metadata.resolve.nodes.map((n) => [n.id, n]));
  const seen = new Set();
  const stack = [metadata.packages.find((p) => p.name === 'sc-glassorb').id];
  while (stack.length) {
    const id = stack.pop();
    if (seen.has(id)) continue;
    seen.add(id);
    for (const dep of nodes.get(id).deps) {
      if (dep.dep_kinds.some((kind) => kind.kind === null)) stack.push(dep.pkg);
    }
  }
  // Packages without a source are our own.
  return [...seen].map((id) => packages.get(id)).filter((p) => p.source)
    .map((p) => ({
      name: `${p.name} ${p.version}`, license: p.license ?? '', source: p.source, authors: p.authors,
      repository: p.repository ?? '', dir: dirname(p.manifest_path), file: p.license_file,
    }));
}

/** The packages that are in the web UI: scripts and fonts. */
function npmPackages() {
  const ui = join(root, 'ui');
  return [...Object.keys(json(join(ui, 'package.json')).dependencies), ...BUNDLED_DEV].map((name) => {
    const dir = join(ui, 'node_modules', name);
    if (!existsSync(dir)) throw new Error(`${dir} is missing: run "npm ci" in ui/ first`);
    const pkg = json(join(dir, 'package.json'));
    return { name: `${name} ${pkg.version}`, license: pkg.license ?? '', dir };
  });
}

const MIT = (holder) => `MIT License

Copyright (c) ${holder}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.`;

const BSD3 = (holder) => `BSD 3-Clause License

Copyright (c) ${holder}

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.`;

function holder(crate) {
  const names = crate.authors.map((author) => author.replace(/\s*<[^>]*>/, '').trim()).filter(Boolean);
  return names.join(', ') || `the ${crate.repository.replace(/\/$/, '').split('/').pop()} authors`;
}

/** The standard text for a crate that names its licence but ships no file. */
function standardText(crate, all) {
  const choices = crate.license.replaceAll('/', ' OR ').split(' OR ').map((choice) => choice.trim());
  if (choices.includes('MIT')) return MIT(holder(crate));
  if (choices.includes('BSD-3-Clause')) return BSD3(holder(crate));
  // The other licences name no holder in their text: take it from a crate that ships it.
  for (const donor of all) {
    if (!choices.includes(donor.license)) continue;
    const files = licenseFiles(donor.dir);
    if (files.length === 1) return text(join(donor.dir, files[0]));
  }
  return null;
}

const rust = crates();
const sdk = rust.filter((crate) => crate.source.includes(SDK));
if (!sdk.length) throw new Error(`no crate of ${SDK} found`);
const sdkRoot = dirname(resolve(sdk[0].dir, sdk[0].file));
const others = rust.filter((crate) => !sdk.includes(crate));

// Packages with the same text share one entry.
const entries = new Map();
const add = (name, content) => entries.set(content, [...(entries.get(content) ?? []), name]);
const missing = [];
for (const item of [...npmPackages(), ...others]) {
  const files = licenseFiles(item.dir);
  for (const file of files) add(`${item.name} (${item.license})`, text(join(item.dir, file)));
  if (files.length) continue;
  const standard = item.authors ? standardText(item, others) : null;
  if (standard) add(`${item.name} (${item.license}, standard text)`, standard);
  else missing.push(`${item.name} (${item.license || 'no licence named'})`);
}
if (missing.length) {
  console.error(`No licence text for:\n- ${missing.join('\n- ')}`);
  process.exit(1);
}
add('Microsoft Edge WebView2 loader', text(join(root, 'docs/licenses/webview2-loader.txt')));

const rule = '='.repeat(78);
const block = (names, content) => [rule, ...[...new Set(names)].sort((a, b) => a.localeCompare(b)), rule, '', content, ''];
const out = [
  'LICENCES OF SC GLASSORB', '',
  'SC GlassOrb contains the Star Citizen SDK, fonts and open source software. Each part keeps its own licence, printed below.', '',
  'Crates under MPL-2.0 are used unchanged; their source code is on https://crates.io.', '',
  'The hologram figure is made from "Body Male - Realistic" (Dan Ulrich) and "Skeleton - Realistic" (Paul Kotelevets), Blender Studio, CC0 1.0.', '',
  'The voice of the alerts was made with Kokoro-82M (hexgrad), Apache License 2.0. The model is not part of the app.', '',
  ...block(['SC GlassOrb'], text(join(root, 'LICENSE'))),
  ...block([`Star Citizen SDK (${sdk.map((crate) => crate.name).sort().join(', ')})`],
    `${text(join(sdkRoot, 'NOTICE'))}\n\n${text(join(sdkRoot, 'LICENSE'))}`),
  ...[...entries].map(([content, names]) => [names, content])
    .sort((a, b) => a[0][0].localeCompare(b[0][0])).flatMap(([names, content]) => block(names, content)),
];
const target = join(root, 'ui/public/licenses.txt');
mkdirSync(dirname(target), { recursive: true });
writeFileSync(target, out.join('\n'));
console.log(`${target}: the SDK, ${others.length} crates, ${entries.size} texts`);
