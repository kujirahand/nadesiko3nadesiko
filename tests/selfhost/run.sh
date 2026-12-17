#!/bin/sh
# セルフホストのテスト: 1段（gonako→nnako）と2段（gonako→nnako→nnako）を実行し、
# 両方が期待する終了コード（と出力）になり、互いに一致することを確かめる
# 使い方: sh tests/selfhost/run.sh [all]
#   all を付けると、処理系の全ソースも比べる（数分かかる）
#   環境変数 NNAKO で実行するコマンドを差し替えられる（このテスト自体の回帰テスト用）
set -eu
cd "$(dirname "$0")/../.."
NNAKO=${NNAKO:-./bin/nnako}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ok=0
ng=0
start=$(date +%s)

# 単独でコンパイルできるソース（これ以外は、他のファイルの関数がなく ir がエラーになる）
standalone="src/builtins/josi.nako3 src/builtins/table.nako3 src/common/error.nako3
src/common/pos.nako3 src/common/util.nako3 src/lexer/prepare.nako3
src/parser/ast.nako3 src/vm/frame.nako3 src/vm/value.nako3"

fail() {
  ng=$((ng + 1))
  printf 'NG nnako %s: %s\n' "$label" "$1"
  head -n 6 "$tmp/stage1" | cut -c 1-200
}

# check 終了コード 期待出力ファイル 引数...
#   期待出力ファイルが「-」なら出力の中身は1段と2段の一致だけを見る
check() {
  want=$1
  expected=$2
  shift 2
  label=$*
  s1=0
  "$NNAKO" "$@" > "$tmp/stage1" 2>&1 < "$tmp/stdin" || s1=$?
  s2=0
  "$NNAKO" run src/main.nako3 "$@" > "$tmp/stage2" 2>&1 < "$tmp/stdin" || s2=$?
  if [ "$s1" != "$want" ] || [ "$s2" != "$want" ]; then
    fail "終了コード 期待=$want 1段=$s1 2段=$s2"
  elif ! cmp -s "$tmp/stage1" "$tmp/stage2"; then
    fail "1段と2段の出力が違います"
    diff "$tmp/stage1" "$tmp/stage2" | head -n 6 | cut -c 1-200 || true
  elif [ "$expected" != "-" ] && ! cmp -s "$expected" "$tmp/stage1"; then
    fail "出力が期待値と違います"
  else
    ok=$((ok + 1))
  fi
}

# 期待する出力を1行で指定する
expect_line() {
  printf '%s\n' "$1" > "$tmp/expected"
}

: > "$tmp/stdin"

# 自己解析: 取り込みを含む処理系全体を構文解析・コンパイルできる（1段）
for sub in ast ir; do
  label="$sub src/main.nako3"
  if "$NNAKO" "$sub" src/main.nako3 > "$tmp/stage1" 2>&1; then
    ok=$((ok + 1))
  else
    fail "自己解析に失敗しました"
  fi
done

# 小さなプログラムの全サブコマンド。run の出力は tests/selfhost/expected/ と比べる
for f in examples/hello.nako3 examples/fib.nako3 tests/selfhost/cases/*.nako3; do
  name=$(basename "$f" .nako3)
  tokens=0
  ast=0
  ir=0
  run=0
  case $name in
    05_syntax_error) ast=1; ir=1; run=1 ;;
    06_runtime_error) run=1 ;;
    07_exit) run=3 ;;
  esac
  check "$tokens" - tokens "$f"
  check "$ast" - ast "$f"
  check "$ir" - ir "$f"
  check "$run" "tests/selfhost/expected/$name.out" run "$f"
done

# CLIそのものの分岐
expect_line 'nnako 0.1.0-dev'
check 0 "$tmp/expected" version
check 1 -
check 1 - run "$tmp/none.nako3"
printf '%s\n' 'コマンドラインを表示' > "$tmp/args.nako3"
expect_line 'x,y'
check 0 "$tmp/expected" run "$tmp/args.nako3" x y
printf '%s\n' '1を表示' > "$tmp/stdin"
expect_line '1'
check 0 "$tmp/expected" run -
: > "$tmp/stdin"

# 処理系のソース。取り込み文を持つファイルの ast/ir は、取り込み先まで合わせると
# gonakoの命令数の上限を超えるので、tokens だけを比べる
if [ "${1:-}" = "all" ]; then
  sources=$(ls src/*.nako3 src/*/*.nako3)
else
  sources="src/common/util.nako3 src/lexer/prepare.nako3 src/vm/value.nako3 src/parser/ast.nako3 src/lexer/scan.nako3"
fi
for f in $sources; do
  check 0 - tokens "$f"
  if ! grep -q '^!「' "$f"; then
    check 0 - ast "$f"
    want=1
    for s in $standalone; do
      if [ "$s" = "$f" ]; then want=0; fi
    done
    check "$want" - ir "$f"
    # 単独でコンパイルできないソースは、その理由でのエラーに限る
    if [ "$want" = 1 ] && ! grep -q 'は存在しません' "$tmp/stage1"; then
      fail "想定外のエラーです"
    fi
  fi
done

end=$(date +%s)
printf 'OK %s / NG %s （%s秒）\n' "$ok" "$ng" "$((end - start))"
[ "$ng" = 0 ]
