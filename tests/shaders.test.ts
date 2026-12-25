import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const files = readdirSync('src', { recursive: true, encoding: 'utf8' })
  .filter((f) => f.endsWith('.glsl'))
  .map((f) => join('src', f))

describe('shaders', () => {
  it('never hands smoothstep its edges in falling order: the result is undefined and differs between graphics cards', () => {
    const wrong: string[] = []
    for (const f of files)
      readFileSync(f, 'utf8')
        .split('\n')
        .forEach((line, i) => {
          for (const m of line.matchAll(/smoothstep\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,/g)) if (Number(m[1]) >= Number(m[2])) wrong.push(`${f}:${i + 1} ${m[0]}`)
        })
    expect(wrong).toEqual([])
  })

  it('never raises a difference to a power unguarded: below zero the result is undefined, and one such pixel spreads through the bloom', () => {
    const wrong: string[] = []
    for (const f of files) {
      const code = readFileSync(f, 'utf8').replace(/\/\*[\s\S]*?\*\/|\/\/.*/g, (comment) => comment.replace(/[^\n]/g, ' '))
      for (const m of code.matchAll(/\bpow\(/g)) {
        // The base without the insides of the functions it calls: what they return is their business.
        let depth = 0
        let base = ''
        const called: boolean[] = []
        for (let i = m.index + 4; i < code.length; i++) {
          const c = code[i]!
          if (c === ',' && depth === 0) break
          if (c === '(') {
            depth++
            called.push(/\w/.test(code[i - 1]!))
          } else if (c === ')') {
            depth--
            called.pop()
          } else if (!called.includes(true)) base += c
        }
        const known = /^\s*1\.0 - (saturate|smoothstep|step|clamp)\s*$/.test(base) || /^\s*vec\d\b/.test(base)
        // mad_common: only reached where the temperature is above 66.
        if (/[^-+*/\s(]\s*-\s*/.test(base) && !known && !/^t - 60\.0$/.test(base.trim())) wrong.push(`${f}:${code.slice(0, m.index).split('\n').length} pow(${base.trim()}`)
      }
    }
    expect(wrong).toEqual([])
  })

  it('uses no word that the shader language keeps for itself: the program would not link and its things would be missing', () => {
    const reserved =
      /\b(coherent|volatile|restrict|readonly|writeonly|resource|atomic_uint|noperspective|patch|sample|subroutine|common|partition|active|asm|class|union|enum|typedef|template|this|goto|inline|noinline|public|static|extern|external|interface|long|short|double|half|fixed|unsigned|superp|input|output|filter|sizeof|cast|namespace|using|[hdf]vec[234])\b/g
    const wrong: string[] = []
    for (const f of files) {
      const code = readFileSync(f, 'utf8').replace(/\/\*[\s\S]*?\*\/|\/\/.*/g, (comment) => comment.replace(/[^\n]/g, ' '))
      code.split('\n').forEach((line, i) => {
        if (!line.startsWith('#include')) for (const m of line.matchAll(reserved)) wrong.push(`${f}:${i + 1} ${m[0]}`)
      })
    }
    expect(wrong).toEqual([])
  })

  it('only includes chunks that exist', () => {
    const chunks = new Set(readdirSync('src/render/chunks').map((f) => f.replace(/\.glsl$/, '')))
    const missing: string[] = []
    for (const f of files) for (const m of readFileSync(f, 'utf8').matchAll(/^#include <(\w+)>/gm)) if (!chunks.has(m[1]!)) missing.push(`${f}: ${m[1]}`)
    expect(missing).toEqual([])
  })
})
