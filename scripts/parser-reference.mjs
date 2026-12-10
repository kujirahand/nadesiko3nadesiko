// 本家TS版の構文解析器で期待値を作る開発用スクリプト
//   node scripts/parser-reference.mjs --write tests/parser/*.json  ケースの ast を埋める
//   node scripts/parser-reference.mjs --diff FILE.nako3...         nnako と本家のASTを比べる
// 命令の助詞は nnako と同じ表（src/builtins/josi.nako3）を本家にも与えて、条件をそろえる
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { isDeepStrictEqual } from 'node:util'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const upstream = resolve(process.env.NAKO3_SRC || resolve(root, '../nadesiko3/core/src'))
const load = (name) => import(pathToFileURL(resolve(upstream, name)).href)
const { NakoLexer } = await load('nako_lexer.mjs')
const { NakoPrepare } = await load('nako_prepare.mjs')
const { NakoLogger } = await load('nako_logger.mjs')
const { NakoParser } = await load('nako_parser3.mjs')

const josiSource = readFileSync(resolve(root, 'src/builtins/josi.nako3'), 'utf8')
const builtins = JSON.parse(josiSource.slice(josiSource.indexOf('『') + 1, josiSource.lastIndexOf('』')))

const strip = (name) => String(name ?? '').replace(/^main__/, '')

// 本家のASTを nnako の形にそろえる
function normalize (node) {
  const out = { type: node.type, josi: node.josi || '', line: node.line }
  const blocks = () => (node.blocks || []).map(normalize)
  switch (node.type) {
    case 'nop': case 'eol': case 'break': case 'continue':
      out.josi = ''
      break
    case 'number': case 'string': case 'bigint':
      out.value = node.value
      break
    case 'word':
      out.value = strip(node.value)
      break
    case 'func_pointer':
      out.name = strip(node.name ?? node.value)
      out.blocks = blocks()
      break
    case 'def_func': case 'func_obj': {
      out.blocks = blocks()
      out.name = strip(node.name)
      out.varnames = node.meta.varnames || []
      out.argJosi = node.meta.josi || []
      out.funcPointers = (node.meta.funcPointers || []).map(v => v === null ? 0 : 1)
      break
    }
    case 'ref_array':
      out.name = normalize(node.name)
      out.index = node.index.map(normalize)
      break
    case 'ref_array_value':
      out.name = node.name
      out.index = node.index.map(normalize)
      break
    case 'inc':
      out.blocks = blocks()
      out.name = normalize(node.name)
      out.isDec = node.isDec ? 1 : 0
      break
    case 'for':
      out.blocks = blocks()
      out.word = strip(node.word)
      out.flagDown = node.flagDown ? 1 : 0
      out.flagUp = node.flagUp ? 1 : 0
      out.loopDirection = node.loopDirection || ''
      break
    case 'foreach':
      out.blocks = blocks()
      out.word = strip(node.word)
      break
    case 'switch':
      out.blocks = blocks()
      out.case_count = node.case_count
      break
    case 'def_local_varlist':
      out.blocks = blocks()
      out.names = node.names.map(n => ({ type: 'word', josi: n.josi || '', line: n.line, value: strip(n.value) }))
      out.vartype = node.vartype
      break
    default:
      out.blocks = blocks()
      if (node.name !== undefined) { out.name = strip(node.name) }
      if (node.operator !== undefined) { out.operator = node.operator }
      if (node.vartype !== undefined) { out.vartype = node.vartype }
  }
  return out
}

// 本家でソースを構文解析する
function reference (code) {
  const logger = new NakoLogger()
  const lexer = new NakoLexer(logger)
  lexer.modList.push('main')
  for (const [name, f] of Object.entries(builtins)) {
    lexer.funclist.set(name, { type: 'func', josi: f.josi, isVariableJosi: f.var === 1, fn: null, asyncFn: false })
  }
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
  const parser = new NakoParser(logger)
  parser.setFuncList(lexer.funclist)
  parser.modList = []
  return normalize(parser.parse(tokens, 'main.nako3'))
}

// キーを並べ替えて比較・表示できる形にする
const stable = (v) => Array.isArray(v)
  ? v.map(stable)
  : (v && typeof v === 'object') ? Object.fromEntries(Object.keys(v).sort().map(k => [k, stable(v[k])])) : v

// 最初に違うノードの場所を返す
function firstDiff (a, b, path = '$') {
  if (isDeepStrictEqual(a, b)) { return '' }
  if (a && b && typeof a === 'object' && typeof b === 'object') {
    for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) {
      const d = firstDiff(a[key], b[key], `${path}.${key}`)
      if (d) { return d }
    }
  }
  return `${path}\n  本家 : ${JSON.stringify(a)?.slice(0, 300)}\n  nnako: ${JSON.stringify(b)?.slice(0, 300)}`
}

const [mode, ...files] = process.argv.slice(2)
if (mode === '--write') {
  for (const file of files) {
    const data = JSON.parse(readFileSync(file, 'utf8'))
    const lines = data.cases.map(c => {
      if (!c.error && !c.manual) { c.ast = reference(c.code) }
      return '    ' + JSON.stringify(c)
    })
    writeFileSync(file, `{\n  "group": ${JSON.stringify(data.group)},\n  "description": ${JSON.stringify(data.description)},\n  "cases": [\n${lines.join(',\n')}\n  ]\n}\n`)
  }
} else if (mode === '--diff') {
  let failed = 0
  for (const file of files) {
    let expected, actual, expectedError, actualError
    try { expected = stable(reference(readFileSync(file, 'utf8'))) } catch (e) { expectedError = String(e.message).split('\n')[0] }
    try {
      actual = stable(JSON.parse(execFileSync(resolve(root, 'bin/nnako'), ['ast', file], { encoding: 'utf8', maxBuffer: 1 << 29, input: '' })))
    } catch (e) { actualError = String(e.stdout || e.message).split('\n')[0] }
    if (expectedError && actualError) {
      console.log(`OK ${file} (両方エラー)`)
    } else if (expectedError || actualError) {
      failed++
      console.log(`NG ${file}\n  本家 : ${expectedError || '成功'}\n  nnako: ${actualError || '成功'}`)
    } else if (isDeepStrictEqual(expected, actual)) {
      console.log(`OK ${file}`)
    } else {
      failed++
      console.log(`NG ${file} ${firstDiff(expected, actual)}`)
    }
  }
  process.exit(failed > 0 ? 1 : 0)
} else {
  console.error('使い方: node scripts/parser-reference.mjs (--write|--diff) FILE...')
  process.exit(1)
}
