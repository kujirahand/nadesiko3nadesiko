# テストの方針

## 1. 層ごとのテスト

| フォルダ | ケースの形 | 比べるもの |
| --- | --- | --- |
| `tests/lexer/*.json` | `{name, code, tokens, funcs?}` または `{name, code, error}` | トークン列（`type`/`value`/`josi`/`line` だけ比較）と、関数表の引数の助詞 |
| `tests/parser/*.json` | `{name, code, ast}` または `{name, code, error}` | AST（キーを並べ替えたJSON） |
| `tests/compiler/*.json` | `{name, code, ir}` | IR（命令列を1行1命令のテキストにして比較） |
| `tests/run/*.json` | `{name, code, out}` または `{name, code, error: {kind, line, file?, message?}}` | 実行結果の出力、またはエラーの種類と行。指定があればファイル名とメッセージも比較する |
| `compat/cases/*.json` | gonakoの互換fixture | 実行結果（段階5から） |

ケースファイルは gonako の `testdata/compat/cases/*.json` と同じ書式（`{group, description, cases: [...]}`）に揃えます。

```json
{
  "group": "lexer_number",
  "description": "数値リテラルのトークン化",
  "cases": [
    {"name": "整数と助詞", "code": "3を表示", "tokens": [
      {"type": "number", "value": 3, "josi": "を", "line": 1},
      {"type": "word", "value": "表示", "josi": "", "line": 1}
    ]}
  ]
}
```

## 2. テストランナー

`tests/run.nako3`（なでしこ製）。

```text
gonako --longtime-error tests/run.nako3 [層] [ケースファイル…] [--filter 名前]
```

- 処理系の各層の入口関数（`字句解析`・`構文解析`・`コンパイル`・`実行`）を `取り込む` で直接呼ぶ
  （サブプロセスを起動しないので速い）
- 実行テストでは `表示` の出力先を配列に差し替えて集め、`out` と比べる
- 例外は `エラー監視` で受け止め、`error` の期待値と照合する
- 結果は `OK 120 / NG 3` の形で出し、NGがあれば終了コード1（`終わる` に相当する命令を確認して使う）
- 差分は「期待値」「結果」を整形JSONで並べて表示する
- 段階0では空のケース配列を許す。`cases` の欠落、未実装のケース、フィルタに一致するケースがない場合は失敗する
- `sh tests/harness/regression.sh` でランナーの失敗判定と空白を含むパスの受け渡しを検証する

## 3. 期待値の作り方

- **実行結果（`tests/run`）の期待値は gonako で実際に動かして作る**。
  `node scripts/make-expected.mjs tests/run/XX.json` で `code` を gonako に流し、`out` を埋める（gonakoで再現できないケースは `"manual": true`）。
  取り込みを使うケースは `"file"` に仮のファイルパスを書く。`{name, smoke_lexer}` は、字句解析器の実ソースを nnako 上で動かした結果と直接呼んだ結果を比べる
- トークンの期待値は本家TS版の字句解析器で作る: `code` だけ書いて
  `node scripts/lexer-reference.mjs --write tests/lexer/XX.json`（`../nadesiko3/core/src` のビルド済み `.mjs` が必要）。
  本家と意図的に変えるケースは `"manual": true` を付けて手で書く。生成結果はレビューする
- `just lexer-diff FILE.nako3` で、任意のソースのトークン列を本家と比べられる
- ASTは本家と同じ形なので、期待値は `node scripts/parser-reference.mjs --write tests/parser/XX.json` で作る。
  エラーのケースは手で書く。`just parser-diff FILE.nako3` で任意のソースを本家と比べられる
- 本家TS版と gonako で結果が違うケースは、gonako の `docs/differences.md` を確認し、どちらに合わせたかをケースの `description` に書く

## 4. 互換fixture

- `sh scripts/sync-compat.sh` で `nadesiko3go/testdata/compat/{cases,expected}` を `compat/` へコピーし、
  コピー元のコミットを `compat/SOURCE` に書く
- `just compat` で通過率を出し、`docs/compat-status.md` に記録する（段階5から）
- ランナーは `tests/compat.nako3`。1件でも不一致があれば終了コード1になる（CIでは回さないので手元で実行する）
- 対象は `01_literal`〜`09_error`。`10_async`・`11_regexp` は対象外から始める

## 5. セルフホストのテスト（段階6）

- `sh tests/selfhost/run.sh`（`just selfhost`）が、同じ引数を1段（gonako→nnako）と2段（gonako→nnako→nnako）で実行し、
  両方が期待する終了コードになり、`tokens`・`ast`・`ir`・`run` の出力が一致することを確かめる。
  両方が同じエラーで失敗しても成功にしない
- 小さなプログラムは `tests/selfhost/cases/`、`run` の期待出力は `tests/selfhost/expected/` に置く（正常終了のものは gonako の出力と照合して作った）。
  ケースを足すときに終了コードが0でなければ、`run.sh` の `case` に書く
- この判定自体は `tests/harness/regression.sh` で、壊れた nnako に差し替えて失敗することを確かめる
- 3段の一致は `tests/selfhost/stage3.sh`（`just selfhost-native`）が `examples/hello.nako3` で確かめる。
  命令数の上限を避けるため、`just build-native` の実行ファイルを使う
- `just selfhost all` は処理系の全ソースも比べる
- 時間がかかるので `just test` には含めない。制限と実測は [selfhost.md](selfhost.md)

## 6. CI

- GitHub Actions で gonako をインストール（nadesiko3go のリリースバイナリ）して 3段の一致テスト（`just selfhost-native`）だけを回す。`just test`・`just compat`・`just selfhost`・`sh tests/harness/regression.sh` は手元で実行する
- 使う gonako のバージョンは `.gonako-version` に固定し、上げるときはPRで行う
