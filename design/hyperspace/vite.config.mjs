// Builds the preview page as one HTML file: the real panel from ui/src with the draft effect on top.
// Run from ui/ (its packages are used): npx vite build --config ../design/hyperspace/vite.config.mjs

import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const ui = resolve(here, '../../ui');
const { svelte } = await import(pathToFileURL(resolve(ui, 'node_modules/@sveltejs/vite-plugin-svelte/src/index.js')).href);

const preview = {
  name: 'glassorb-hyperspace-preview',
  enforce: 'pre',
  resolveId(source, importer) {
    if (/\/backend$/.test(source) && importer && !importer.startsWith(here)) return resolve(here, 'src/backend.ts');
    if (source === 'svelte' || source.startsWith('svelte/')) return this.resolve(source, resolve(ui, 'src/panel/main.ts'), { skipSelf: true });
  },
  // Only the three ships of the preview, not all models.
  transform(code, id) {
    if (id.endsWith('/shipModels.ts')) {
      return code.replace("'./ships/*.png'", "'./ships/{RSI_Constellation_Andromeda,ANVL_Hornet_F7C_Mk2,DRAK_Cutlass}.*.png'");
    }
  },
};

const oneFile = {
  name: 'one-file',
  enforce: 'post',
  generateBundle(_, bundle) {
    const page = bundle['index.html'];
    for (const [name, item] of Object.entries(bundle)) {
      if (name.endsWith('.js')) {
        page.source = page.source.replace(/<script type="module"[^>]*><\/script>/, '');
        page.source = page.source.replace('</body>', () => `<script type="module">${item.code.replaceAll('</script', '<\\/script')}</script>\n</body>`);
        delete bundle[name];
      } else if (name.endsWith('.css')) {
        page.source = page.source.replace(/<link rel="stylesheet"[^>]*>/, () => `<style>${item.source}</style>`);
        delete bundle[name];
      }
    }
  },
};

export default {
  root: here,
  base: './',
  plugins: [preview, svelte({ configFile: false }), oneFile],
  build: { outDir: 'dist', emptyOutDir: true, target: 'chrome110', assetsInlineLimit: 1e8, cssCodeSplit: false, modulePreload: false, rollupOptions: { output: { codeSplitting: false } } },
};
