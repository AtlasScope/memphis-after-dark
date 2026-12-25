import { readdirSync, readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { tidyShader } from '../tools/tidyShader'

/** The words and signs a compiler sees, with comments gone. */
const tokens = (s: string): string[] =>
  s
    .replace(/\/\*[\s\S]*?\*\//gu, ' ')
    .replace(/\/\/[^\n]*/gu, '')
    .match(/[A-Za-z_]\w*|\d*\.?\d+(?:[eE][-+]?\d+)?\.?|\n(?=\s*#)|\S/gu) ?? []

describe('shader sources in the published build', () => {
  it('lose comments and spaces and nothing else', () => {
    expect(tidyShader('/** Two\n lines. */\nfloat f( vec2 a ) { // why\n  return a.x - -a.y;\n}')).toBe('\n\nfloat f(vec2 a){\nreturn a.x - -a.y;\n}')
    expect(tidyShader('#define HALF (0.5) // half\n#define TWICE(x) ((x) * 2.0)')).toBe('#define HALF (0.5)\n#define TWICE(x) ((x) * 2.0)')
    expect(tidyShader('a = b > 0.0 ? c : -d;')).toBe('a=b>0.0?c:-d;')
  })

  it('mean the same to a compiler, for every shader there is', () => {
    let before = 0
    let after = 0
    for (const folder of ['src/render/shaders', 'src/render/chunks'])
      for (const name of readdirSync(folder).filter((n) => n.endsWith('.glsl'))) {
        const source = readFileSync(`${folder}/${name}`, 'utf8')
        const tidy = tidyShader(source)
        expect(tokens(tidy), name).toEqual(tokens(source))
        expect(tidy.split('\n').length, name).toBe(source.split('\n').length)
        before += source.length
        after += tidy.length
      }
    expect(after).toBeLessThan(before * 0.85)
  })
})
