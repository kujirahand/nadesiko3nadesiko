// tests/run/*.json の out を、gonako で code を実際に動かして作る
// 使い方: node scripts/make-expected.mjs tests/run/XX.json
// "manual": true・"error"・"smoke_lexer" を持つケースは書き換えない
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync, unlinkSync } from 'node:fs'
import { dirname } from 'node:path'

for (const file of process.argv.slice(2)) {
  const data = JSON.parse(readFileSync(file, 'utf8'))
  for (const c of data.cases) {
    if (c.manual || c.error || c.smoke_lexer !== undefined) continue
    // 取り込みの相対パスを解決できるよう、"file" があればその場所に一時ファイルを作る
    const dir = c.file ? dirname(c.file) : dirname(file)
    const tmp = `${dir}/.expected-${process.pid}.nako3`
    writeFileSync(tmp, c.code + '\n')
    try {
      c.out = execFileSync('gonako', ['--longtime-error', tmp], { encoding: 'utf8', input: '' })
    } finally {
      unlinkSync(tmp)
    }
  }
  writeFileSync(file, JSON.stringify(data, null, 2) + '\n')
}
