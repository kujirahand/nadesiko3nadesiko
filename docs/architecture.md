# 全体構成

## 1. 処理の流れ

```text
ソース文字列
  │ prepare（前処理: 全角→半角・改行の統一）
  ▼
文字配列（文字列分解した配列）
  │ lexer（字句解析）
  ▼
トークン配列  ── 事前走査で「関数表」（関数名→引数の助詞）を作る
  │ parser（構文解析）
  ▼
AST（辞書の木。JSONに直列化できる）
  │ typecheck（型検査。なでしこ静・段階2。型を照合し checkedType を書き戻す）
  ▼
AST（型つき）
  │ compiler（スコープ解決・制御構文の展開）
  ▼
IR（命令配列 + 定数表 + 関数表）
  │ vm（値スタックで実行。組み込み命令はgonakoへ委譲）
  ▼
実行結果
```

各層の出力はすべて **JSONに直列化できる値（数値・文字列・真偽・配列・辞書）だけ** で表します。
関数（無名関数）を入れてよいのは、VMの組み込み命令表と実行時の値だけです。
こうしておくと、層ごとに `JSONエンコード` してテストの期待値と比べられ、
将来は他の実装（本家・gonako）と層単位で差し替えて比べられます。

## 2. フォルダ構成

```text
nadesiko3nadesiko/
├── AGENTS.md                AIエージェント向け規約（docs/AGENTS.md を移す）
├── CLAUDE.md                「@AGENTS.md」の1行だけ
├── README.md                概要と使い方
├── LICENSE
├── justfile                 test / run / tokens / ast / ir / compat などの入口
├── bin/
│   └── nnako                `gonako --longtime-error src/main.nako3 "$@"` を包むシェルスクリプト
├── src/
│   ├── main.nako3           CLIのエントリ。サブコマンド（run / tokens / ast / ir）を振り分ける
│   ├── common/
│   │   ├── error.nako3      エラー値の作成（種類・メッセージ・行）と投げ方
│   │   ├── pos.nako3        ソース位置（ファイル・行・列）
│   │   └── util.nako3       配列・文字判定などの小物（数字か、英字か、空白か…）
│   ├── lexer/
│   │   ├── prepare.nako3    前処理（全角→半角、文字列リテラル内は保つ）
│   │   ├── josi.nako3       助詞の一覧と、語末から助詞を切り出す処理
│   │   ├── base.nako3       字句解析の状態を扱う小物
│   │   ├── rules.nako3      トークン規則（数値・文字列・演算子・単語）
│   │   ├── scan.nako3       文字配列 → トークン配列
│   │   ├── lexer.nako3      入口。各段を順に呼ぶ
│   │   ├── strexpand.nako3  文字列展開「{式}」の分解
│   │   ├── indent.nako3     インデント構文の変換
│   │   ├── funcscan.nako3   ● 関数定義の事前走査 → 関数表
│   │   └── replace.nako3    走査後の単語の置き換え（関数名・負の数・助詞）
│   ├── parser/
│   │   ├── ast.nako3        ASTノードを作る関数群（ノードの形はここに集約）
│   │   ├── base.nako3       トークンの読み進め・先読み・期待するトークンの検査
│   │   ├── expr.nako3       式（優先順位・単項・添字・括弧・リテラル）
│   │   ├── value.nako3      変数・添字・配列と辞書・無名関数
│   │   ├── call.nako3       助詞による関数呼び出しの解決
│   │   ├── stmt.nako3       文（もし・関数定義・戻る・エラー監視…）
│   │   ├── loop.nako3       繰り返しと条件分岐
│   │   ├── let.nako3        代入・宣言・増減
│   │   ├── import.nako3     取り込み文の展開（取り込み先を先に並べる）
│   │   └── parser.nako3     入口。ソース → AST
│   ├── typecheck/
│   │   └── typecheck.nako3  型検査（なでしこ静・段階2）。入口。AST → 型つきAST
│   ├── rustgen/
│   │   ├── types.nako3      Rust生成（試作）の型変換まわり
│   │   ├── expr.nako3       Rust生成（試作）の式の生成
│   │   ├── rustgen.nako3    Rust生成（試作）。入口。型つきAST → Rustソース（→ docs/rustgen.md）
│   │   └── rustgen-main.nako3  Rust生成のCLIドライバ
│   ├── compiler/
│   │   ├── scope.nako3      変数のスコープ解決（大域・ローカル・捕獲）
│   │   ├── emit.nako3       命令の書き出し・ジャンプ先の後埋め・IR整形
│   │   ├── expr.nako3       式のコード生成（演算・短絡論理・添字・呼び出し）
│   │   ├── loop.nako3       繰り返し構文と脱出のコード生成
│   │   ├── stmt.nako3       文・条件分岐・代入・関数定義・エラー監視のコード生成
│   │   └── compiler.nako3   入口。AST → IR
│   ├── vm/
│   │   ├── value.nako3      実行時の値の扱い（真偽判定・文字列化・比較）
│   │   ├── ops.nako3        演算子の実装
│   │   ├── frame.nako3      呼び出しフレーム
│   │   ├── higher.nako3     関数の値を受け取る命令（配列マップなど）
│   │   └── vm.nako3         入口。IRの実行ループ
│   └── builtins/
│       ├── josi.nako3       命令の助詞の表（生成物。構文解析で使う）
│       ├── table.nako3      組み込み命令表（名前→助詞・本体）の組み立て
│       ├── system.nako3     表示・型変換など
│       ├── string.nako3     文字数・置換・連結…
│       ├── text.nako3       文字列の加工・検索
│       ├── math.nako3       計算・判定・型変換
│       ├── array.nako3      配列と辞書（配列追加・要素数・辞書キー列挙…）
├── tests/
│   ├── run.nako3            テストランナー（→ testing.md）
│   ├── lexer/*.json         { name, code, tokens } のケース集
│   ├── parser/*.json        { name, code, ast } のケース集
│   ├── compiler/*.json      { name, code, ir } のケース集
│   └── run/*.json           { name, code, out } のケース集（実行結果）
├── compat/
│   ├── SOURCE               同期元（nadesiko3go のコミット）
│   ├── cases/               gonako の testdata/compat/cases から同期
│   └── expected/            同上
├── examples/                動作確認用のサンプル（hello.nako3, fib.nako3 …）
├── scripts/
│   ├── sync-compat.sh       compat/ の同期（段階5）
│   ├── make-expected.mjs    実行テストの期待値を gonako で作る
│   ├── lexer-reference.mjs  本家の字句解析器でトークンの期待値を作る・比べる
│   ├── parser-reference.mjs 本家の構文解析器でASTの期待値を作る・比べる
│   └── gen-builtin-josi.mjs 命令の助詞表を生成する
└── docs/                    設計ドキュメント（本フォルダ）
```

### ルール

- **層をまたぐ参照は入口ファイルだけ**にする。例えば compiler は `parser/ast.nako3` のノード定義を読んでよいが、
  `parser/expr.nako3` の内部関数は呼ばない
- 1ファイルは目安 500行まで。大きくなったら分ける
- `取り込む` は `src/main.nako3` からの相対パスで統一する（どこから実行しても同じになるように、
  `bin/nnako` はカレントを変えずに `src/main.nako3` の絶対パスで起動する）

## 3. 各層の境界（データの形）

詳細は各ドキュメントに書きます。ここでは概要だけ。

### トークン（→ [lexer.md](lexer.md)）

```json
{"type": "word", "value": "表示", "josi": "", "line": 3, "col": 1}
```

### AST（→ [parser.md](parser.md)）

```json
{"type": "func", "name": "表示", "args": [{"type": "string", "value": "こんにちは"}], "line": 1}
```

### IR（→ [ir-vm.md](ir-vm.md)）

```json
{
  "version": 1,
  "consts": ["こんにちは"],
  "funcs": [{"name": "main", "params": [], "nlocals": 0,
             "code": [["const", 0, 0, 1], ["builtin", 12, 1, 1], ["pop", 0, 0, 1], ["end", 0, 0, 1]]}],
  "main": 0
}
```

命令は `[命令名, A, B, 行]` の4要素配列。gonakoの `ir.Inst{Op, A, B, Pos}` と同じ考え方です。

## 4. CLI

```text
nnako run   FILE [引数...]   実行する
nnako tokens FILE            トークン列をJSONで出す
nnako ast   FILE             ASTをJSONで出す
nnako ir    FILE             IRを読みやすい形で出す（--json でJSON）
nnako version                バージョン
```

`FILE` に `-` を渡すと標準入力から読む（`標準入力全取得`）。
テストやセルフホストの多段実行で使います。

## 5. エラー

- エラーは辞書 `{"kind": "文法エラー", "message": "…", "file": "…", "line": 3}` で作り、
  `エラー発生` で投げる（gonako の例外機構に乗る）。メッセージにJSONを埋めて投げ、受け側でデコードする
- 表示形式はgonakoに合わせる: `[文法エラー]FILE(3行目): メッセージ`
- 種類は `文法エラー` / `実行時エラー` / `内部エラー`（処理系のバグ）の3つから始める
