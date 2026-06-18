import { defineConfig } from 'vite';

// Inline Vite-plugin: konverterer streambim-widget-api/src/index.js fra
// blandet ESM+CJS til ren ESM. Kilden bruker `import ... from 'penpal'`
// (ESM) øverst og `module.exports = definition()` (CJS) på slutten —
// @rollup/plugin-commonjs håndterer ikke dette mixed-tilfellet riktig
// (exportMode='none' for ESM-filer). Pluginen erstatter den siste
// `module.exports = ...`-setningen med `export default ...`.
function streambimEsmPlugin() {
  return {
    name: 'streambim-esm',
    transform(code, id) {
      if (!id.includes('streambim-widget-api') || !id.includes('src/index.js')) return null;
      // Erstatt `!function(root, name, definition) { ... }(window, 'StreamBIM', function() {...})`
      // med en default-eksport. Enklere tilnærming: erstatt module.exports-mønsteret.
      if (!code.includes('module.exports')) return null;
      // Erstatt CJS-eksportmønsteret med en ESM default-eksport.
      // Mønsteret: !function(root, name, definition){ ... }(window, 'StreamBIM', function(){ ... })
      // Vi wrapper hele UMD-kroppen til å returnere verdien som default-eksport.
      const transformed = code
        // Erstatt UMD-wrapperen: `!function (root, name, definition) { if (typeof module != 'undefined' && module.exports) module.exports = definition() ...}(window, 'StreamBIM', function () {`
        // med en enkel ESM default-eksport av definition()-returverdien.
        .replace(
          /^!function\s*\(root,\s*name,\s*definition\)\s*\{[\s\S]*?\}\(window,\s*'StreamBIM',\s*function\s*\(\)\s*\{/m,
          'export default (function () {'
        )
        // Avslutt: `  }\n);\n` → `})();\n`
        .replace(/^\s*\}\n\);\s*$/m, '})();\n');
      // Fail-fast: hvis ingen regex traff, er kildeformatet endret — avbryt med klar feilmelding.
      if (transformed === code) {
        this.error(`[streambim-esm] klarte ikke transformere ${id} — endret kildeformat i streambim-widget-api?`);
      }
      return { code: transformed, map: null };
    },
  };
}

export default defineConfig({
  server: {
    port: 5173,
    open: true,
  },
  resolve: {
    alias: {
      // Bruk kilden fremfor IIFE-dist-bundelen: src/index.js er UMD-wrapper med
      // ESM-import øverst og module.exports nederst (blandet ESM + CJS).
      // streambimEsmPlugin (over) konverterer kilden til ren ESM ved build-tid.
      'streambim-widget-api': 'streambim-widget-api/src/index.js',
    },
  },
  build: {
    target: 'es2022', // es2022+ kreves for top-level await (brukt i main.js)
    commonjsOptions: {
      // Kilden blander ESM-import og module.exports — aktiver transformering
      // slik at @rollup/plugin-commonjs prosesserer denne filen.
      transformMixedEsModules: true,
    },
  },
  plugins: [streambimEsmPlugin()],
});
