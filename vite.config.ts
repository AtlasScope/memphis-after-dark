import { createHash } from 'node:crypto'
import { readdirSync, readFile, readFileSync, renameSync, stat } from 'node:fs'
import { extname, join, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig, type Plugin } from 'vite'
import { tidyShader } from './tools/tidyShader.ts'

const TYPES: Record<string, string> = { '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp' }

/**
 * The city's data files keep their names from build to build, so the folder they are published in carries a fingerprint
 * of what is inside. Browsers may then keep every file for good, and a new version never mixes with an old one.
 *
 * In development the folder is read from the disk each time: the pipeline writes new files into it while the server runs,
 * and Vite only knows those that were there when it started.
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
    configureServer(server) {
      const root = resolve(folder)
      server.middlewares.use('/data', (req, res) => {
        const path = join(root, decodeURIComponent((req.url ?? '').split('?')[0] ?? ''))
        const missing = () => void res.writeHead(404).end()
        if (!path.startsWith(root + sep)) return missing()
        stat(path, (none, info) => {
          if (none || !info.isFile()) return missing()
          const tag = `W/"${info.size}-${info.mtimeMs}"`
          if (req.headers['if-none-match'] === tag) return void res.writeHead(304).end()
          readFile(path, (error, bytes) => {
            if (error) return missing()
            res
              .writeHead(200, { 'Content-Type': TYPES[extname(path)] ?? 'application/octet-stream', 'Content-Length': bytes.length, ETag: tag, 'Cache-Control': 'no-cache' })
              .end(bytes)
          })
        })
      })
    },
  }
}

/** Shaders travel without comments and indentation: they are a good part of the script. */
function tidyShaders(): Plugin {
  return {
    name: 'tidy-shaders',
    apply: 'build',
    enforce: 'pre',
    load(id) {
      const [path, query] = id.split('?')
      return path!.endsWith('.glsl') && query === 'raw' ? `export default ${JSON.stringify(tidyShader(readFileSync(path!, 'utf8')))}` : null
    },
  }
}

/**
 * Pages that show a link want the full address of its picture. Vercel names the project's own address while it builds; without
 * one the picture keeps its relative address, which some of them understand.
 */
function pictureAddress(host = process.env['VERCEL_PROJECT_PRODUCTION_URL'] ?? process.env['VERCEL_URL'] ?? ''): Plugin {
  return {
    name: 'picture-address',
    apply: 'build',
    transformIndexHtml: (html) => (/^[a-z0-9.-]+$/i.test(host) ? html.replace('content="./social.jpg"', `content="https://${host}/social.jpg"`) : html),
  }
}

export default defineConfig({
  base: './',
  plugins: [fingerprintData(), tidyShaders(), pictureAddress()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  build: {
    target: 'es2022',
    assetsInlineLimit: 2048,
    chunkSizeWarningLimit: 900,
    sourcemap: false,
  },
  worker: { format: 'es', plugins: () => [tidyShaders()] },
  // Several people and scripts may use one dev server at once: HMR=0 keeps pages from reloading under them.
  server: { host: '127.0.0.1', port: 5173, hmr: process.env['HMR'] === '0' ? false : undefined },
})
