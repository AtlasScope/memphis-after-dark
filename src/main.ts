import './ui/styles/index.css'
import { App } from './app/App'
import { NO_WEBGL, showProblem } from './app/problems'
import { readHints } from './app/tier'

const hints = readHints()
const canvas = document.getElementById('view') as HTMLCanvasElement
let app: App | null = null
if (hints.webgl2)
  try {
    app = new App(new URLSearchParams(location.search), canvas, hints)
  } catch (e) {
    console.error(e)
  }
if (app) {
  app.expose()
  await app.run()
} else showProblem(NO_WEBGL)
