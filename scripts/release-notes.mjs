// Prints the text of a GitHub release: the section of the version in WHATS_NEW.md, how to install,
// the SHA-256 of the files, and the section of the version in CHANGELOG.md.
//
//   node scripts/release-notes.mjs <folder with the files of the release>

import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = (path) => readFileSync(join(root, path), 'utf8').replace(/\r\n/g, '\n');
const folder = process.argv[2];
const version = read('Cargo.toml').match(/\[workspace\.package\][^[]*?\nversion = "([^"]+)"/)?.[1];
if (!folder || !version) throw new Error('usage: node scripts/release-notes.mjs <folder with the files of the release>');

const files = readdirSync(folder).filter((name) => name.endsWith('.exe')).sort().reverse();
const setup = `SC-GlassOrb-${version}-setup.exe`;
const portable = `SC-GlassOrb-${version}-portable.exe`;
for (const name of [setup, portable]) if (!files.includes(name)) throw new Error(`${name} is not in ${folder}`);
const sha256 = (name) => createHash('sha256').update(readFileSync(join(folder, name))).digest('hex');

const escaped = version.replace(/\./g, '\\.');
const section = (path, heading) => {
  const text = read(path).match(new RegExp(`^## ${heading}.*\\n([\\s\\S]*?)(?=^## |(?![\\s\\S]))`, 'm'))?.[1].trim();
  if (!text) throw new Error(`${path} has no section for ${version}`);
  return text;
};
const news = section('WHATS_NEW.md', `${escaped}$`);
const changes = section('CHANGELOG.md', `\\[${escaped}\\]`);

console.log(`An unofficial, free touch panel for Star Citizen. It is independent and neither endorsed nor supported by Roberts Space Industries or Cloud Imperium Games.

## What's new

${news}

## Download

- **\`${setup}\`**: the installer, for most players. No administrator rights needed.
- **\`${portable}\`**: runs from any folder without an installation.

Needs 64-bit Windows 10 or 11, and Star Citizen 5.0 or later. How to set it up: [README](https://github.com/marcsinmt-cyber/SC-GlassOrb#install).

**Windows warns about these files**, because they are not digitally signed. Choose **More info**, then **Run anyway**. If Smart App Control is on in Windows 11, it can block the app completely, and Windows has no exception for a single app.

To check that your download is the original file, compare its SHA-256 (PowerShell: \`Get-FileHash <file>\`):

\`\`\`
${files.map((name) => `${sha256(name)}  ${name}`).join('\n')}
\`\`\`

What the app does with your data: [PRIVACY.md](https://github.com/marcsinmt-cyber/SC-GlassOrb/blob/v${version}/PRIVACY.md). Support: marcsin.mt@gmail.com

## Changes

${changes}`);
