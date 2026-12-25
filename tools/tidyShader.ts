/**
 * Shader sources without what only people need: comments, indentation, spare spaces. Lines stay where they are, so the
 * numbers in a compiler's message still fit. Used by the build; the development server sends the files as they are.
 */
export function tidyShader(source: string): string {
  return source
    .replace(/\/\*[\s\S]*?\*\//gu, (c) => '\n'.repeat(c.split('\n').length - 1) || ' ')
    .replace(/\/\/[^\n]*/gu, '')
    .split('\n')
    .map((line) => {
      const l = line.trim().replace(/\s+/gu, ' ')
      // In a directive a space decides between a value and a list of parameters. Plus and minus may stand before a sign.
      return l.startsWith('#') ? l : l.replace(/ ?([{}();,=*/<>?:|&![\]]) ?/gu, '$1')
    })
    .join('\n')
    .replace(/\n{2,}/gu, (gap) => (gap.length > 40 ? '\n'.repeat(40) : gap))
}
