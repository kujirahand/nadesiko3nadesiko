#!/bin/sh
# セルフホストのテスト: 1段（gonako→nnako）と2段（gonako→nnako→nnako）の出力と終了コードを比べる
# 使い方: sh tests/selfhost/run.sh [all]
#   all を付けると、処理系の全ソースも比べる（数分かかる）
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ok=0
ng=0
start=$(date +%s)

# 同じ引数を1段と2段で実行して比べる
compare() {
  s1=0
  ./bin/nnako "$@" > "$tmp/stage1" 2>&1 < "$tmp/stdin" || s1=$?
  s2=0
  ./bin/nnako run src/main.nako3 "$@" > "$tmp/stage2" 2>&1 < "$tmp/stdin" || s2=$?
  if [ "$s1" = "$s2" ] && cmp -s "$tmp/stage1" "$tmp/stage2"; then
    ok=$((ok + 1))
  else
    ng=$((ng + 1))
    printf 'NG nnako %s (終了コード 1段=%s 2段=%s)\n' "$*" "$s1" "$s2"
    diff "$tmp/stage1" "$tmp/stage2" | head -n 6 | cut -c 1-200 || true
  fi
}

: > "$tmp/stdin"

# 自己解析: 取り込みを含む処理系全体を構文解析・コンパイルできる（1段）
for sub in ast ir; do
  if ./bin/nnako "$sub" src/main.nako3 > "$tmp/stage1" 2>&1; then
    ok=$((ok + 1))
  else
    ng=$((ng + 1))
    printf 'NG 自己解析 nnako %s src/main.nako3\n' "$sub"
    head -n 6 "$tmp/stage1"
  fi
done

# 小さなプログラムの全サブコマンド
for f in examples/hello.nako3 examples/fib.nako3 tests/selfhost/cases/*.nako3; do
  for sub in tokens ast ir run; do
    compare "$sub" "$f"
  done
done

# CLIそのものの分岐
compare version
compare
compare run "$tmp/none.nako3"
printf '%s\n' 'コマンドラインを表示' > "$tmp/args.nako3"
compare run "$tmp/args.nako3" x y
printf '%s\n' '1を表示' > "$tmp/stdin"
compare run -
: > "$tmp/stdin"

# 処理系のソース。取り込み文を持つファイルの ast/ir は、取り込み先まで合わせると
# gonakoの命令数の上限を超えるので、tokens だけを比べる
if [ "${1:-}" = "all" ]; then
  sources=$(ls src/*.nako3 src/*/*.nako3)
else
  sources="src/common/util.nako3 src/lexer/scan.nako3 src/parser/expr.nako3 src/compiler/scope.nako3"
fi
for f in $sources; do
  compare tokens "$f"
  if ! grep -q '^!「' "$f"; then
    compare ast "$f"
    compare ir "$f"
  fi
done

end=$(date +%s)
printf 'OK %s / NG %s （%s秒）\n' "$ok" "$ng" "$((end - start))"
[ "$ng" = 0 ]
