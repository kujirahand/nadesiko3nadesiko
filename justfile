# nadesiko3nadesiko タスク定義

# 全層または指定層のテストを実行
test *args:
    gonako --longtime-error tests/run.nako3 {{args}}

# なでしこプログラムを実行
run file *args:
    ./bin/nnako run {{file}} {{args}}

# トークン列をJSONで表示
tokens file:
    ./bin/nnako tokens {{file}}

# ASTをJSONで表示
ast file:
    ./bin/nnako ast {{file}}

# IRを表示
ir file:
    ./bin/nnako ir {{file}}

# バージョンを表示
version:
    ./bin/nnako version

# 互換fixtureの通過率を計測（段階5で実装）
compat:
    @echo "compat は段階5で実装予定です"

# セルフホストのテストを実行（段階6で実装）
selfhost:
    @echo "selfhost は段階6で実装予定です"
