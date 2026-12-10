# 構文解析（parser）とASTの設計

参照元: 本家 `nadesiko3/core/src/nako_parser3.mts`・`nako_parser_base.mts`・`nako_ast.mts`、
gonako `internal/parser`・`internal/ast`。

## 1. 方針

- **再帰下降**で書く。本家 `nako_parser3` の関数（`ySentence`・`yIF`・`yValue`…）と
  なるべく1対1に対応させ、対応関係をコメントに書く（例: `# 本家 yIF 相当`）
- 状態（読み位置・トークン配列・関数表）は1つの辞書 `P` にまとめ、各関数に渡す
  （大域変数に頼るとセルフホストで多段実行したときに衝突しやすいため）
- 失敗したら直ちに `文法エラー` を投げる。エラー回復はしない

```text
P = {"tokens": [...], "i": 0, "funcs": 関数表, "file": "a.nako3", "stack": []}
```

## 2. 式と語順

なでしこの文は「値を並べて最後に関数」という語順です。

```nako3
「こんにちは」を表示
AとBを足す
(1+2)を表示
```

本家と同じく**値スタック方式**で解決します。

1. 文の先頭から、助詞付きの値（`「こんにちは」を`、`Aと`、`Bを`）を順に読み、`P["stack"]` に積む
2. 関数名の単語が来たら、関数表から引数の助詞リストを引く
3. 引数を**後ろから**スタックと照合して取り出す（助詞が一致するものを優先、足りなければ
   `それ` を補う等の規則は本家 `yCall` 系に合わせる）
4. 取り出した結果の呼び出し自体も値として積む（`連文`: `AとBを足して表示` に対応）
5. 文末でスタックに余りがあればエラー

式の内部（演算子）は優先順位法で解きます。

| 優先度（低→高） | 演算子 |
| --- | --- |
| 1 | `または` `\|\|` `かつ` `&&`（同じ優先度） |
| 2 | `=` `==` `!=` `<` `>` `<=` `>=` `===` `!==` |
| 3 | `&`（文字列連結） |
| 4 | `+` `-` `<<` `>>` `>>>` |
| 5 | `*` `/` `÷` `%` `÷÷` |
| 6 | `^` `**` |
| 高 | 単項演算、添字、括弧、リテラル、変数、関数呼び出し |

二項演算子の優先度は本家 `nako_parser_const.mts` の `opPriority` に合わせる。`1 または 0 かつ 0` のような混在式を回帰例とし、結合順序は本家の解析結果で確認する。
`=` が代入か比較かは文脈で決める（文頭の `単語 =` は代入、`もし` の条件内は比較）。

## 3. 文とASTの種類

種類名と子の並びは本家 `nako_ast.mts` / `nako_parser3.mts` に合わせています。

| 構文 | ASTの `type` | 子・キー |
| --- | --- | --- |
| 文の列 | `block` | `blocks` |
| 改行 | `eol` | |
| `A=式` / `Aは式` | `let` | `name`、`blocks=[値]` |
| `A[i]=式` | `let_array` | `name`、`blocks=[値, 添字…]` |
| `定数 A=式` / `Aとは変数` | `def_local_var` | `name`、`vartype`、`blocks=[値]` |
| `変数[A,B]=式` / `A,B=式` | `def_local_varlist` | `names`、`vartype`、`blocks=[値]` |
| `増やす` / `減らす` | `inc` | `name`、`blocks=[増減量]`、`isDec` |
| `もし … 違えば …` | `if` | `blocks=[条件, 真, 偽]` |
| `N回` | `repeat_times` | `blocks=[回数, 本体]` |
| `AからBまで繰り返す` | `for` | `blocks=[始, 終, 増分, 本体]`、`word`、`flagUp`、`flagDown`、`loopDirection` |
| `条件の間` | `while` | `blocks=[条件, 本体]` |
| `後判定` | `atohantei` | `blocks=[条件, 本体]` |
| `配列を反復` | `foreach` | `blocks=[対象, 本体]`、`word` |
| `条件分岐` | `switch` | `blocks=[式, 既定, 条件1, 本体1, …]`、`case_count` |
| `抜ける` / `続ける` / `戻る` | `break` / `continue` / `return` | `return` は `blocks=[値]` |
| `エラー監視` | `try_except` | `blocks=[本体, 失敗時]` |
| `●(引数)関数名` / 無名関数 | `def_func` / `func_obj` | `name`、`varnames`、`argJosi`、`funcPointers`、`blocks=[本体]` |
| 関数呼び出し | `func` | `name`、`blocks=[引数…]` |
| 関数の参照 / 戻り値の呼び出し | `func_pointer` / `call_value` | |
| 連文 | `renbun` | `blocks=[左, 右]` |
| 演算 / 否定 | `op` / `not` | `operator`、`blocks` |
| `A[0]` / `[1,2][0]` | `ref_array` / `ref_array_value` | `name`、`index` |
| 配列・辞書 | `json_array` / `json_obj` | `blocks`（辞書は キー,値 の順） |
| 数値・文字列・変数 | `number` / `bigint` / `string` / `word` | `value` |
| 省略した子 | `nop` | |

### 未対応（文法エラーにする）

`取り込む`（段階4）、「もし」式（`if_expr`）、プロパティ `$`、`??`、`●テスト:`。
`実行速度優先`・`パフォーマンスモニタ適用`・DNCLも扱いません。

## 4. ASTの形

すべてのノードは辞書で、`type`・`josi`・`line` を持ちます。

```json
{"type": "func", "name": "表示", "josi": "", "line": 1,
 "blocks": [{"type": "string", "value": "abc", "josi": "を", "line": 1}]}
```

- ノードを作るのは `parser/ast.nako3` の関数だけ
- **`null` を使わない。** 省略できる子ノードは `{"type": "nop"}` を入れる
- パーサー内部では、空の辞書 `{}` を「読めなかった」の意味で使う（ASTには入れない）
- 変数名にモジュール名（`main__`）は付けない。スコープの解決は段階3のコンパイラで行う

## 4.1 命令の助詞表

組み込み命令の名前と助詞は `src/builtins/josi.nako3` にあり、
`node scripts/gen-builtin-josi.mjs` が `gonako doc "*"` から生成します（命令名は送り仮名を省いた形）。
可変長引数の命令は本家の `isVariableJosi` に合わせて生成スクリプトに列挙しています。
字句解析では組み込み命令は `word` のままで、構文解析の入口で `func` に置き換えます。

## 5. テスト

`tests/parser/*.json` に `{name, code, ast}` または `{name, code, error}` を置きます。
比較はキーを並べ替えたJSON文字列どうしで行います（→ [testing.md](testing.md)）。

## 6. 本家との比較と実測

ASTは本家と同じ形にすると決めました。`just parser-diff FILE.nako3` で本家の構文解析器と比べられます
（本家にも同じ助詞表を与えます）。
実測（2026-12-10、gonako v3.8.13、darwin/arm64）: 処理系の全ソースを連結した約4000行の `nnako ast` が0.61秒。

## 7. 未決事項

- 「もし」式・プロパティ `$` をいつ足すか（段階5の互換fixtureを見て決める）
- `取り込む` 先の関数を関数表に足す方法（段階4）
