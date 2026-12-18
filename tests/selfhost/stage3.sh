#!/bin/sh
# 3段の一致テスト: 1段・2段・3段の出力と終了コードが一致することを確かめる
# 3段は gonako の命令数の上限に達するので、just build-native の実行ファイルを使う
# 使い方: sh tests/selfhost/stage3.sh   （環境変数 NNAKO で実行ファイルを差し替えられる）
set -eu
cd "$(dirname "$0")/../.."
NNAKO=${NNAKO:-./dist/nnako-native}
if [ ! -x "$NNAKO" ]; then
  echo "$NNAKO がありません。先に just build-native を実行してください" >&2
  exit 1
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ok=0
ng=0
start=$(date +%s)

# check 終了コード 期待出力ファイル サブコマンド ファイル
#   期待出力ファイルが「-」なら出力の中身は各段の一致だけを見る
check() {
  want=$1
  expected=$2
  shift 2
  s1=0
  "$NNAKO" "$@" > "$tmp/stage1" 2>&1 < /dev/null || s1=$?
  s2=0
  "$NNAKO" run src/main.nako3 "$@" > "$tmp/stage2" 2>&1 < /dev/null || s2=$?
  s3=0
  "$NNAKO" run src/main.nako3 run src/main.nako3 "$@" > "$tmp/stage3" 2>&1 < /dev/null || s3=$?
  reason=""
  if [ "$s1" != "$want" ] || [ "$s2" != "$want" ] || [ "$s3" != "$want" ]; then
    reason="終了コード 期待=$want 1段=$s1 2段=$s2 3段=$s3"
  elif ! cmp -s "$tmp/stage1" "$tmp/stage2"; then
    reason="1段と2段の出力が違います"
  elif ! cmp -s "$tmp/stage1" "$tmp/stage3"; then
    reason="1段と3段の出力が違います"
  elif [ "$expected" != "-" ] && ! cmp -s "$expected" "$tmp/stage1"; then
    reason="出力が期待値と違います"
  fi
  if [ -z "$reason" ]; then
    ok=$((ok + 1))
  else
    ng=$((ng + 1))
    printf 'NG nnako %s: %s\n' "$*" "$reason"
    head -n 6 "$tmp/stage3" | cut -c 1-200
  fi
  printf '  %s（開始から%s秒）\n' "$*" "$(($(date +%s) - start))"
}

f=examples/hello.nako3
check 0 - tokens "$f"
check 0 - ast "$f"
check 0 - ir "$f"
check 0 tests/selfhost/expected/hello.out run "$f"

end=$(date +%s)
printf 'OK %s / NG %s （%s秒）\n' "$ok" "$ng" "$((end - start))"
[ "$ng" = 0 ]
