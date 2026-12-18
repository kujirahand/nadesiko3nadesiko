# nadesiko3nadesiko --- なでしこでなでしこを作る

- 日本語プログラミング言語「なでしこ3」のパーサーとVMを、**なでしこ自身で**書くプロジェクト
- 親言語（実行環境）は **gonako（nadesiko3go）**。本リポジトリのコードはすべて `.nako3`
- 発端: nadesiko3go#583 / nadesiko3#2717
- 最終ゴールは**セルフホスト**（本処理系で本処理系自身を実行できる）
- 仕様の正は本家TS版（`nadesiko3`）。実装の参考はgonako（`nadesiko3go`）

---

## AIエージェントの応答について

- 必ず日本語で応答して
- ソースコードのコメントは日本語で書いて
- PRのレビューを依頼されたら結果をPRに対するコメントとして書き込んで
- GitHubのPRは勝手にマージしたり閉じたりしない

---

## 参照するリポジトリ

ローカルに次がある前提です（無ければ clone する。本リポジトリのコミットには含めない）。

| パス | 用途 |
| --- | --- |
| `../nadesiko3/core/src/` | 本家TS版。`nako_lexer.mts`・`nako_lex_rules.mts`・`nako_josi_list.mts`・`nako_parser3.mts`・`nako_ast.mts` が仕様の正 |
| `../nadesiko3go/` | gonako。`internal/lexer`・`internal/parser`・`internal/ir`・`internal/vm`、互換fixture `testdata/compat` |

---

## フォルダ構成

→ [`docs/architecture.md`](docs/architecture.md)

```text
src/       処理系本体（common / lexer / parser / compiler / vm / builtins、入口は main.nako3）
tests/     層ごとのテストケース（JSON）とテストランナー run.nako3
compat/    gonakoから同期した互換fixture
examples/  サンプルプログラム
scripts/   同期・期待値生成などの補助
bin/nnako  起動スクリプト
docs/      設計ドキュメント
```

---

## よく使うコマンド

```bash
just test              # 全層のテスト
just test lexer        # 層を絞る
just build             # 単一の実行ファイル dist/nnako を作る
just run examples/hello.nako3
just tokens FILE       # トークン列を表示
just lexer-diff FILE   # 本家TS版とトークン列を比較
just parser-diff FILE  # 本家TS版とASTを比較
just ast FILE          # ASTを表示
just ir FILE           # IRを表示
just compat            # 互換fixtureの通過率
just build-native      # Goに変換してビルドする（go と ../nadesiko3go が必要）
just selfhost-native   # 3段の一致テスト
just selfhost          # セルフホストのテスト（遅い。all で全ソース）
```

gonakoを直接呼ぶときは**必ず `gonako --longtime-error`** を使う（命令数の上限で対話待ちになるため）。

---

## コーディング規約（なでしこ）

### セルフホストのために

処理系のソースは、処理系自身が解釈できる機能だけで書きます。**使ってよい機能**:

- 変数・代入、四則演算・比較・`&`、`もし`/`違えば`/`ここまで`
- `N回`、`AからBまで繰り返す`、`の間`、`反復`（`対象`・`対象キー`）、`抜ける`、`続ける`
- 配列・辞書のリテラルと添字、`それ`
- `!「相対パス」を取り込む`
- ユーザー関数 `●(AとBを)関数名`、`戻る`、再帰、`関数名(A, B)` の形の呼び出し
- 定数 `改行`・`タブ`、命令 `ASC`・`CHR`・`文字列分解`・`配列追加`・`配列削除`・`配列只結合`・`配列結合`・
  `配列ポップ`・`配列挿入`・`配列ソート`・`変数型確認`・`要素数`・`文字数`・`辞書キー存在`・`辞書キー列挙`・`実数変換`・`トリム`・`JSONエンコード`・`JSONデコード`・`エラー監視`・`エラー発生`・`開く`・`存在`・`標準入力全取得`・`強制終了`・`コマンドライン`
- 文字列展開 `「{A}」`
- 組み込み命令は `src/builtins/` に登録済みのものだけ

**使わない機能**（処理系がまだ対応していない／セルフホストを遠ざけるもの）:

- インデント構文、DNCL、`条件分岐`（対応するまで）、非同期命令、正規表現
- 無名関数・クロージャ（`src/builtins/` の組み込み表を除く）
- 送り仮名の揺れに頼る書き方。関数名は定義と同じ表記で呼ぶ

使える機能を増やしたら、このリストを更新してください。

### 書き方

- 関数は `●(引数)関数名` で、1関数1役割。関数の前に `# 説明` コメントを書く
- 状態は辞書（例: パーサーの `P`、VMの `V`）にまとめて引数で渡し、**大域変数を増やさない**
- ASTノードは `src/parser/ast.nako3` の作成関数でだけ作る
- 層をまたいで呼べるのは各層の入口ファイルの関数だけ
- `null`・`未定義` をデータに入れない（JSONで消える）。省略は空ノード `{"type":"nop"}`
- 本家の関数に対応する箇所は `# 本家 nako_parser3.yIF 相当` のように対応を書く
- 1ファイル500行を目安に分ける

### 速度

→ [`docs/gonako-notes.md`](docs/gonako-notes.md)

- 文字列を1文字ずつ見るときは `文字列分解` で配列にしてから（`抜き出す` のループは二乗時間）
- 結果は配列に `配列追加` で溜め、最後にまとめて連結する
- 遅いと感じたら推測で直さず、`/usr/bin/time -p` で測ってから直す。結果はドキュメントに残す

---

## 作業の進め方

- 実装計画は [`docs/plan.md`](docs/plan.md)。いまどの段階かを確認してから着手する
- 1PR = 1機能 + テスト。**テストを先に書く**
- 実行結果の期待値は gonako で実際に動かして作る（→ [`docs/testing.md`](docs/testing.md)）
- gonakoの挙動で新しく分かったことは `docs/gonako-notes.md` に追記する
- 設計を変えたら該当ドキュメント（lexer / parser / ir-vm）も同じPRで直す
- コミット前に `just test` を通す

---

## 設計ドキュメント

| ドキュメント | 内容 |
| --- | --- |
| [`docs/plan.md`](docs/plan.md) | 段階と完了条件、リスク |
| [`docs/architecture.md`](docs/architecture.md) | フォルダ構成・処理の流れ・CLI・エラー |
| [`docs/lexer.md`](docs/lexer.md) | 字句解析 |
| [`docs/parser.md`](docs/parser.md) | 構文解析とAST |
| [`docs/ir-vm.md`](docs/ir-vm.md) | IR・VM・組み込み命令の委譲 |
| [`docs/testing.md`](docs/testing.md) | テスト |
| [`docs/selfhost.md`](docs/selfhost.md) | セルフホストの状況と制限 |
| [`docs/gonako-notes.md`](docs/gonako-notes.md) | gonakoで書くときの注意 |
