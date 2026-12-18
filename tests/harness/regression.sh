#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '%s\n' '{"cases":[]}' > "$tmp/empty suite.json"
printf '%s\n' '{}' > "$tmp/missing.json"
printf '%s\n' '{"cases":[{"name":"誤った期待値のケース","code":"1を表示","out":"誤った期待値"}]}' > "$tmp/case.json"
expect_failure() {
  if "$@" > "$tmp/output" 2>&1; then
    cat "$tmp/output"
    printf '失敗すべきコマンドが成功しました\n' >&2
    exit 1
  fi
}
just test "$tmp/empty suite.json" > "$tmp/output"
expect_failure just test "$tmp/missing.json"
grep -F 'cases がありません' "$tmp/output" > /dev/null
expect_failure just test "$tmp/case.json"
grep -F 'NG [run] 誤った期待値のケース' "$tmp/output" > /dev/null
expect_failure just test "$tmp/case.json" --filter 存在しない
grep -F 'フィルタに一致するケースがありません' "$tmp/output" > /dev/null
expect_failure just test --filter
grep -F -- '--filter に名前を指定してください' "$tmp/output" > /dev/null
# 不正なケースファイルは原因を示して失敗する。
for value in null 0 '""' '{}'; do
  printf '{"cases":%s}\n' "$value" > "$tmp/invalid.json"
  expect_failure just test "$tmp/invalid.json"
  grep -E 'cases (がありません|は配列でなければなりません)' "$tmp/output" > /dev/null
done
for value in '[]' '0' '"text"' 'null'; do
  printf '%s\n' "$value" > "$tmp/invalid.json"
  expect_failure just test "$tmp/invalid.json"
  grep -F 'テストファイルのトップレベルは辞書でなければなりません' "$tmp/output" > /dev/null
done
expect_failure just test --filter ''
grep -F -- '--filter に名前を指定してください' "$tmp/output" > /dev/null
expect_failure just test --filter --filter
grep -F -- '--filter に名前を指定してください' "$tmp/output" > /dev/null
printf '%s\n' '{"cases":[{"name":"空白 を含む名前","code":"1を表示","out":"誤り"}]}' > "$tmp/filter.json"
expect_failure just test "$tmp/filter.json" --filter '空白 を含む'
grep -F 'NG [run] 空白 を含む名前' "$tmp/output" > /dev/null
expect_failure ./bin/nnako ir --jsno examples/hello.nako3
grep -F '不明なオプションです: --jsno' "$tmp/output" > /dev/null
expect_failure ./bin/nnako ir examples/hello.nako3 examples/hello.nako3
grep -F 'ファイルは1つだけ指定してください' "$tmp/output" > /dev/null
mkdir "$tmp/bin"
cat > "$tmp/bin/gonako" <<'SCRIPT'
#!/bin/sh
printf '%s\n' "$@" > "$NNAKO_TEST_ARGS"
SCRIPT
chmod +x "$tmp/bin/gonako"
export NNAKO_TEST_ARGS="$tmp/args"
PATH="$tmp/bin:$PATH"
export PATH
for subcommand in run tokens ast ir; do
  rm -f "$NNAKO_TEST_ARGS"
  just "$subcommand" '空白 を含む.nako3' > "$tmp/output" 2>&1
  tail -n 2 "$tmp/args" > "$tmp/actual"
  printf '%s\n' "$subcommand" '空白 を含む.nako3' > "$tmp/expected"
  cmp "$tmp/expected" "$tmp/actual"
done
rm -f "$NNAKO_TEST_ARGS"
just run '空白 を含む.nako3' '追加 引数' > "$tmp/output" 2>&1
tail -n 3 "$tmp/args" > "$tmp/actual"
printf '%s\n' run '空白 を含む.nako3' '追加 引数' > "$tmp/expected"
cmp "$tmp/expected" "$tmp/actual"
# セルフホストのテストは、1段と2段が同じ失敗をしても正常ケースを成功にしない
cat > "$tmp/bin/broken-nnako" <<'SCRIPT'
#!/bin/sh
printf '%s\n' '[文法エラー]同じエラー'
exit 1
SCRIPT
# 終了コード0でも、出力が期待値と違えば失敗にする
cat > "$tmp/bin/silent-nnako" <<'SCRIPT'
#!/bin/sh
exit 0
SCRIPT
chmod +x "$tmp/bin/broken-nnako" "$tmp/bin/silent-nnako"
expect_failure env NNAKO="$tmp/bin/broken-nnako" sh tests/selfhost/run.sh
grep -F 'NG nnako run examples/hello.nako3: 終了コード 期待=0 1段=1 2段=1' "$tmp/output" > /dev/null
expect_failure env NNAKO="$tmp/bin/silent-nnako" sh tests/selfhost/run.sh
grep -F 'NG nnako run examples/hello.nako3: 出力が期待値と違います' "$tmp/output" > /dev/null
# 3段の一致テストも、全段が同じ失敗をしたら失敗にする
expect_failure env NNAKO="$tmp/bin/broken-nnako" sh tests/selfhost/stage3.sh
grep -F 'NG nnako run examples/hello.nako3: 終了コード 期待=0 1段=1 2段=1 3段=1' "$tmp/output" > /dev/null
