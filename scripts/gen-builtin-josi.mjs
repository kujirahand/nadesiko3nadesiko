// gonako の命令一覧から、構文解析で使う助詞の表 src/builtins/josi.nako3 を作る
//   node scripts/gen-builtin-josi.mjs
import { execFileSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const doc = JSON.parse(execFileSync('gonako', ['doc', '*'], { encoding: 'utf8', maxBuffer: 1 << 26 }))
const version = execFileSync('gonako', ['-v'], { encoding: 'utf8' }).split('\n')[0].trim()

// 最後の引数を何個でも受け取れる命令（本家の isVariableJosi）
const variadic = new Set(['合計', '連続加算', 'MAX', '最大値', 'MIN', '最小値', '連続表示', '連続無改行表示',
  '連結', '文字列連結'])

// 字句解析と同じ規則で送り仮名を省く
const trimOkurigana = (s) => {
  if (!/^[ぁ-ん]/.test(s)) { return s.replace(/[ぁ-ん]+/g, '') }
  if (/^[ぁ-ん]+$/.test(s)) { return s }
  return s.replace(/[ぁ-ん]+$/g, '')
}

const table = {}
for (const c of doc.commands) {
  if (c.type !== 'func') { continue }
  const name = trimOkurigana(c.name)
  table[name] = { josi: c.josi || [], var: variadic.has(c.name) ? 1 : 0 }
}
const lines = Object.keys(table).sort().map(k => `${JSON.stringify(k)}:${JSON.stringify(table[k])}`)
const json = `{\n${lines.join(',\n')}\n}`
if (json.includes('』')) { throw new Error('JSONに』が含まれています') }
writeFileSync(resolve(root, 'src/builtins/josi.nako3'), `# 組み込み命令の助詞の表（構文解析で使う）
# scripts/gen-builtin-josi.mjs で生成した。手で編集しない（${version}）

# 命令名 → {"josi": 引数ごとの助詞, "var": 可変長なら1} の表を返す
●組込助詞表作成
　JSONデコード(『${json}』)で戻る
ここまで
`)
console.log(`${lines.length}件を書き出しました`)
