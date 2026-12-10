// 本家TS版の字句解析器で期待値を作る開発用スクリプト
//   node scripts/lexer-reference.mjs --write tests/lexer/*.json  ケースの tokens / funcs を埋める
//   node scripts/lexer-reference.mjs --diff FILE.nako3...        nnako と本家のトークン列を比べる
// 本家の場所は環境変数 NAKO3_SRC で変えられる（既定: ../nadesiko3/core/src）
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const upstream = resolve(process.env.NAKO3_SRC || resolve(root, '../nadesiko3/core/src'))
const load = (name) => import(pathToFileURL(resolve(upstream, name)).href)
const { NakoLexer } = await load('nako_lexer.mjs')
const { NakoPrepare } = await load('nako_prepare.mjs')
const { NakoLogger } = await load('nako_logger.mjs')

// 本家でソースを字句解析する
function reference (code) {
  const lexer = new NakoLexer(new NakoLogger())
  lexer.modList.push('main')
  const raw = (src, line) => lexer.tokenize(NakoPrepare.getInstance().convert(src).map(v => v.text).join(''), line, 'main.nako3')
  const expand = (tokens) => {
    for (let i = 0; i < tokens.length; i++) {
      if (tokens[i].type !== 'code') { continue }
      const child = lexer.replaceTokens(raw(tokens[i].value, tokens[i].line), false, 'main.nako3')
      tokens.splice(i, 1, ...expand(child))
      i--
    }
    return tokens
  }
  const tokens = expand(lexer.replaceTokens(raw(code, 1), true, 'main.nako3'))
  const strip = (name) => String(name).replace(/^main__/, '')
  const funcs = {}
  for (const [name, f] of lexer.funclist) { funcs[strip(name)] = f.josi }
  return {
    tokens: tokens.map(t => ({
      type: t.type,
      value: t.type === 'func' || t.type === 'func_pointer' ? strip(t.value) : (t.value ?? ''),
      josi: t.josi || '',
      line: t.line
    })),
    funcs
  }
}

// 1ケースを1行ずつに整えて書き出す
function format (data) {
  const cases = data.cases.map(c => {
    const lines = [`    {"name": ${JSON.stringify(c.name)}, "code": ${JSON.stringify(c.code)}`]
    if (c.manual) { lines.push('     "manual": true') }
    if (c.error) { lines.push(`     "error": ${JSON.stringify(c.error)}`) }
    if (c.funcs) { lines.push(`     "funcs": ${JSON.stringify(c.funcs)}`) }
    if (c.tokens) { lines.push(`     "tokens": [\n${c.tokens.map(t => '       ' + JSON.stringify(t)).join(',\n')}\n     ]`) }
    return lines.join(',\n') + '}'
  })
  return `{\n  "group": ${JSON.stringify(data.group)},\n  "description": ${JSON.stringify(data.description)},\n  "cases": [\n${cases.join(',\n')}\n  ]\n}\n`
}

const [mode, ...files] = process.argv.slice(2)
if (mode === '--write') {
  for (const file of files) {
    const data = JSON.parse(readFileSync(file, 'utf8'))
    for (const c of data.cases) {
      // エラーのケースと、本家と意図的に変えたケース（manual）は手で書く
      if (c.error || c.manual) { continue }
      const result = reference(c.code)
      c.tokens = result.tokens
      if (Object.keys(result.funcs).length > 0) { c.funcs = result.funcs }
    }
    writeFileSync(file, format(data))
  }
} else if (mode === '--diff') {
  let failed = 0
  for (const file of files) {
    const expected = reference(readFileSync(file, 'utf8')).tokens.map(t => JSON.stringify(t))
    const out = execFileSync(resolve(root, 'bin/nnako'), ['tokens', file], { encoding: 'utf8', maxBuffer: 1 << 28, input: '' })
    const actual = JSON.parse(out).tokens.map(t => JSON.stringify({ type: t.type, value: t.value, josi: t.josi, line: t.line }))
    const length = Math.max(expected.length, actual.length)
    let i = 0
    while (i < length && expected[i] === actual[i]) { i++ }
    if (i === length) {
      console.log(`OK ${file} (${length}トークン)`)
    } else {
      failed++
      console.log(`NG ${file} ${i}番目\n  本家 : ${expected.slice(i, i + 4).join(' ')}\n  nnako: ${actual.slice(i, i + 4).join(' ')}`)
    }
  }
  process.exit(failed > 0 ? 1 : 0)
} else {
  console.error('使い方: node scripts/lexer-reference.mjs (--write|--diff) FILE...')
  process.exit(1)
}
