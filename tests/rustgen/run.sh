#!/bin/sh
# Rust生成の試作テスト: サンプルプログラムについて、
#   1段: nnako（gonako上のVM）で実行した出力
#   2段: Rust生成 → rustc でビルド → 実行した出力
# が一致することを確かめる。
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
  "$tmp/$name" > "$tmp/$name.rust.out"
  ./bin/nnako run "$src" > "$tmp/$name.nnako.out"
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
