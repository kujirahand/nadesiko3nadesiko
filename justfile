# nadesiko3nadesiko タスク定義

set positional-arguments

# 単一の実行ファイル dist/nnako を作る（実行に gonako は不要）
build:
    mkdir -p dist
    gonako build src/main.nako3 --out dist/nnako

# Goに変換してビルドし dist/nnako-native を作る（go と ../nadesiko3go が必要）
build-native:
    sh scripts/build-native.sh

# 1段・2段・3段の出力が一致することを確かめる
selfhost-native: build-native
    sh tests/selfhost/stage3.sh

# 全層または指定層のテストを実行
test *args:
    gonako --longtime-error tests/run.nako3 "$@"

# なでしこプログラムを実行
run file *args:
    ./bin/nnako run "$@"

# トークン列をJSONで表示
tokens file:
    ./bin/nnako tokens "$@"

# 本家TS版とトークン列を比べる（開発用。node と ../nadesiko3 が必要）
lexer-diff *files:
    node scripts/lexer-reference.mjs --diff "$@"

# 本家TS版とASTを比べる（開発用）
parser-diff *files:
    node scripts/parser-reference.mjs --diff "$@"

# ASTをJSONで表示
ast file:
    ./bin/nnako ast "$@"

# IRを表示
ir *args:
    ./bin/nnako ir "$@"

# バージョンを表示
version:
    ./bin/nnako version

# 互換fixtureの通過率を計測（-v で不一致を表示、グループ名の一部で絞り込み）
compat *args:
    gonako --longtime-error tests/compat.nako3 "$@"

# セルフホストのテストを実行（all を付けると全ソースを比べる）
selfhost *args:
    sh tests/selfhost/run.sh "$@"
