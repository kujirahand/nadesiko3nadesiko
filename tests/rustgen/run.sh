#!/bin/sh
# Rust生成の試作テスト: サンプルプログラムについて、
#   1段: nnako（gonako上のVM）で実行した出力
#   2段: Rust生成 → rustc でビルド → 実行した出力
# が一致することを確かめる。終了コードも一致を確かめる。
# サンプルに <名前>.err（期待するエラーメッセージ1行）があるものは
# エラー終了系として扱い、次を確かめる。
#   - 両者の終了コードが一致し、0 でないこと
#   - nnako の標準出力から [実行時エラー] の整形行を取り除いたものと、
#     生成側の標準出力が一致すること
#   - 生成側の標準エラーに期待メッセージが含まれること
#     （監視外エラーの報告先は gonako に合わせて標準エラーとする。
#      nnako は整形行を標準出力へ出すため、出力先はここではそろえない）
# 使い方: sh tests/rustgen/run.sh
#   要 gonako と rustc（PATH にあること）
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ok=0
ng=0
for src in tests/rustgen/samples/*.nako3; do
  name=$(basename "$src" .nako3)
  if ! gonako --longtime-error src/rustgen/rustgen-main.nako3 "$src" > "$tmp/$name.rs" 2> "$tmp/$name.gen.log"; then
    ng=$((ng + 1))
    printf 'NG %s: Rust生成に失敗\n' "$name"
    head -n 3 "$tmp/$name.gen.log" | cut -c 1-200
    continue
  fi
  if ! rustc -O -o "$tmp/$name" "$tmp/$name.rs" 2> "$tmp/$name.rustc.log"; then
    ng=$((ng + 1))
    printf 'NG %s: rustc に失敗\n' "$name"
    grep -m 3 '^error' "$tmp/$name.rustc.log" | cut -c 1-200
    continue
  fi
  rcode=0
  "$tmp/$name" > "$tmp/$name.rust.out" 2> "$tmp/$name.rust.err" || rcode=$?
  ncode=0
  ./bin/nnako run "$src" > "$tmp/$name.nnako.out" 2> "$tmp/$name.nnako.err" || ncode=$?
  errfile="${src%.nako3}.err"
  if [ -f "$errfile" ]; then
    expect=$(cat "$errfile")
    grep -v '^\[実行時エラー\]' "$tmp/$name.nnako.out" > "$tmp/$name.nnako.body" || true
    if [ "$rcode" -ne 0 ] && [ "$rcode" -eq "$ncode" ] \
      && diff -q "$tmp/$name.rust.out" "$tmp/$name.nnako.body" > /dev/null \
      && grep -Fq "$expect" "$tmp/$name.rust.err"; then
      ok=$((ok + 1))
      printf 'OK %s\n' "$name"
    else
      ng=$((ng + 1))
      printf 'NG %s: エラー終了の扱いが一致しません (生成側 終了=%s, nnako 終了=%s)\n' "$name" "$rcode" "$ncode"
      printf '  生成側の標準エラー: %s\n' "$(head -n 1 "$tmp/$name.rust.err" | cut -c 1-200)"
      diff "$tmp/$name.nnako.body" "$tmp/$name.rust.out" | head -n 4 | cut -c 1-200 || true
    fi
    continue
  fi
  if [ "$rcode" -ne "$ncode" ]; then
    ng=$((ng + 1))
    printf 'NG %s: 終了コードが一致しません (生成側=%s, nnako=%s)\n' "$name" "$rcode" "$ncode"
    continue
  fi
  if diff -q "$tmp/$name.rust.out" "$tmp/$name.nnako.out" > /dev/null; then
    ok=$((ok + 1))
    printf 'OK %s\n' "$name"
  else
    ng=$((ng + 1))
    printf 'NG %s: 出力が一致しません\n' "$name"
    diff "$tmp/$name.nnako.out" "$tmp/$name.rust.out" | head -n 6 | cut -c 1-200
  fi
done
printf 'OK %s / NG %s\n' "$ok" "$ng"
[ "$ng" -eq 0 ]
