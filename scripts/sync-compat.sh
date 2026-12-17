#!/bin/sh
# gonako の互換fixture（01〜09）を compat/ へ同期する
# 使い方: sh scripts/sync-compat.sh [nadesiko3go のディレクトリ]
set -eu
cd "$(dirname "$0")/.."
SRC=${1:-../nadesiko3go}
rm -rf compat/cases compat/expected
mkdir -p compat/cases compat/expected
for f in "$SRC"/testdata/compat/cases/0[1-9]_*.json; do
  name=$(basename "$f")
  cp "$f" "compat/cases/$name"
  cp "$SRC/testdata/compat/expected/$name" "compat/expected/$name"
done
{
  echo "repository=nadesiko3go"
  echo "commit=$(git -C "$SRC" rev-parse HEAD)"
  echo "fixture_path=testdata/compat"
  echo "--- 上流の同期元 ---"
  cat "$SRC/testdata/compat/SOURCE"
} > compat/SOURCE
