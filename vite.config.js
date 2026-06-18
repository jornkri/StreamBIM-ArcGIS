import { defineConfig } from 'vite';
import { createRequire } from 'module';

export default defineConfig({
  server: {
    port: 5173,
    open: true,
  },
  build: {
    target: 'es2022', // es2022+ kreves for top-level await (brukt i main.js)
    rollupOptions: {
      // streambim-widget-api er en UMD/CJS-pakke (ingen ES-modul-eksport).
      // Vi behandler den som ekstern og mapper default-importen til window.StreamBIM
      // som IIFE-bundelen setter ved innlasting via <script>-tag i index.html.
      external: ['streambim-widget-api'],
      output: {
        globals: {
          'streambim-widget-api': 'StreamBIM',
        },
      },
    },
  },
  optimizeDeps: {
    include: ['streambim-widget-api'],
  },
});