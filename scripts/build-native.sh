#!/bin/sh
# 処理系を Go のソースに変換（gonako gengo）してビルドし、dist/nnako-native を作る
# 必要なもの: go、gonako、nadesiko3go のリポジトリ（環境変数 NADESIKO3GO、既定は ../nadesiko3go）
# ランタイムは .gonako-version のタグのソースを使う（版が違うと実行時エラーになることがある）
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)
repo=${NADESIKO3GO:-../nadesiko3go}
version=$(tr -d '[:space:]' < .gonako-version)

if ! git -C "$repo" rev-parse -q --verify "refs/tags/$version" > /dev/null; then
  echo "$repo にタグ $version がありません。nadesiko3go を clone し、タグを取得してください" >&2
  exit 1
fi
if ! gonako version | grep -q "v$version "; then
  echo "gonako の版が .gonako-version（$version）と違います" >&2
  exit 1
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/runtime" "$work/gen"
git -C "$repo" archive "$version" | tar -x -C "$work/runtime"

gonako gengo src/main.nako3 --out "$work/gen/main.go" > /dev/null
cp "$work/runtime/go.sum" "$work/gen/"
{
  printf 'module nnakonative\n\n'
  grep '^go ' "$work/runtime/go.mod"
  printf '\nrequire github.com/kujirahand/nadesiko3go v0.0.0\n'
  printf 'replace github.com/kujirahand/nadesiko3go => ../runtime\n'
} > "$work/gen/go.mod"

mkdir -p "$root/dist"
(cd "$work/gen" && GOFLAGS=-mod=mod go build -o "$root/dist/nnako-native" .)
echo "dist/nnako-native を作りました"
