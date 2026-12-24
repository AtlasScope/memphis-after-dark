import { createHash } from 'node:crypto'
import { readdirSync, readFileSync, renameSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig, type Plugin } from 'vite'

/**
 * The city's data files keep their names from build to build, so the folder they are published in carries a fingerprint
 * of what is inside. Browsers may then keep every file for good, and a new version never mixes with an old one.
 */
function fingerprintData(folder = 'public/data'): Plugin {
  let out = 'dist'
  let name = 'data'
  return {
    name: 'fingerprint-data',
    config(_, { command }) {
      if (command === 'build') {
        const hash = createHash('sha256')
        const files = readdirSync(folder, { recursive: true, withFileTypes: true }).filter((f) => f.isFile())
        for (const path of files.map((f) => join(f.parentPath, f.name)).sort()) hash.update(path).update(readFileSync(path))
        name = `data-${hash.digest('hex').slice(0, 10)}`
      }
      return { define: { __DATA__: JSON.stringify(`${name}/`) } }
    },
    configResolved(c) {
      out = c.build.outDir
    },
    closeBundle() {
      if (name !== 'data') renameSync(join(out, 'data'), join(out, name))
    },
  }
}

export default defineConfig({
  base: './',
  plugins: [fingerprintData()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  build: {
    target: 'es2022',
    assetsInlineLimit: 2048,
    chunkSizeWarningLimit: 900,
    sourcemap: false,
  },
  worker: { format: 'es' },
  // Several people and scripts may use one dev server at once: HMR=0 keeps pages from reloading under them.
  server: { host: '127.0.0.1', port: 5173, hmr: process.env['HMR'] === '0' ? false : undefined },
})
