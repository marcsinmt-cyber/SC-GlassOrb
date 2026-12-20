// Checks that every file names the same version, so a release cannot go out half prepared.
//
//   node scripts/check-version.mjs            every build: the files agree with Cargo.toml
//   node scripts/check-version.mjs --release  the release workflow: also a release date in
//                                             CHANGELOG.md, WHATS_NEW.md final, tag still free
//
// The version lives in Cargo.toml ([workspace.package] version). Prints it, and writes
// `version=<x.y.z>` to $GITHUB_OUTPUT when that is set.

import { execFileSync } from 'node:child_process';
import { appendFileSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = (path) => readFileSync(join(root, path), 'utf8').replace(/\r\n/g, '\n');
const release = process.argv.includes('--release');
const problems = [];

const workspace = read('Cargo.toml').match(/\[workspace\.package\][^[]*?\nversion = "([^"]+)"/);
if (!workspace) {
  console.error('Cargo.toml: no version under [workspace.package]');
  process.exit(1);
}
const version = workspace[1];
if (!/^\d+\.\d+\.\d+$/.test(version)) problems.push(`Cargo.toml: "${version}" is not a version like 0.1.0`);

const pkg = JSON.parse(read('ui/package.json'));
if (pkg.version !== version) problems.push(`ui/package.json: version ${pkg.version}, expected ${version}`);
const lock = JSON.parse(read('ui/package-lock.json'));
if (lock.version !== version || lock.packages?.['']?.version !== version) {
  problems.push(`ui/package-lock.json: version ${lock.version}, expected ${version} (run npm install in ui/)`);
}

const tauri = JSON.parse(read('apps/desktop/tauri.conf.json'));
if ('version' in tauri) problems.push('apps/desktop/tauri.conf.json: remove "version", the app takes it from Cargo.toml');

for (const name of ['sc-glassorb', 'glassorb-hub-core']) {
  const entry = read('Cargo.lock').match(new RegExp(`\\[\\[package\\]\\]\\nname = "${name}"\\nversion = "([^"]+)"`));
  if (entry?.[1] !== version) problems.push(`Cargo.lock: ${name} ${entry?.[1]}, expected ${version} (run cargo update --workspace)`);
}

const escaped = version.replace(/\./g, '\\.');
const heading = read('CHANGELOG.md').match(new RegExp(`^## \\[${escaped}\\](.*)$`, 'm'));
if (!heading) problems.push(`CHANGELOG.md: no section "## [${version}]"`);
else if (release && !/^ - \d{4}-\d{2}-\d{2}$/.test(heading[1])) {
  problems.push(`CHANGELOG.md: the section must read "## [${version}] - YYYY-MM-DD" for a release`);
}

const news = read('WHATS_NEW.md');
if (!news.includes(`Version ${version}`)) problems.push(`WHATS_NEW.md: does not name "Version ${version}"`);
if (release && /not released yet/i.test(news)) problems.push('WHATS_NEW.md: still says "not released yet"');

if (release) {
  try {
    execFileSync('git', ['ls-remote', '--exit-code', '--tags', 'origin', `refs/tags/v${version}`], { cwd: root, stdio: 'ignore' });
    problems.push(`tag v${version} exists already: raise the version for a new release`);
  } catch (error) {
    // Exit code 2: no such tag, as it should be. Anything else: the check could not run.
    if (error.status !== 2) problems.push(`could not ask GitHub for tag v${version} (git exit code ${error.status})`);
  }
}

if (problems.length) {
  console.error(`Version ${version}${release ? ' (release)' : ''}: not consistent`);
  for (const problem of problems) console.error(`- ${problem}`);
  process.exit(1);
}
console.log(`Version ${version}${release ? ': ready for release' : ': files agree'}`);
if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `version=${version}\n`);
