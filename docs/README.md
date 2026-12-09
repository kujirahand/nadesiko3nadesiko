# nadesiko3nadesiko --- なでしこでなでしこを作る

なでしこ3のパーサーとVMを、**なでしこ自身で**書くプロジェクトです。

- 発端: [nadesiko3go#583「なでしこ自身でなでしこを記述する」](https://github.com/kujirahand/nadesiko3go/issues/583)
  （元は [nadesiko3#2717「なでしこでなでしこを実装し直す」](https://github.com/kujirahand/nadesiko3/issues/2717)）
- 親言語（ホスト）: **gonako（nadesiko3go）**。本リポジトリのなでしこコードは gonako で実行します
- 作るもの: 字句解析 → 構文解析（AST） → コンパイラ（IR） → VM（IR実行）を、すべて `.nako3` で書く

## ドキュメント一覧

| ファイル | 内容 |
| --- | --- |
| [plan.md](plan.md) | 実装計画。段階（マイルストーン）と完了条件 |
| [architecture.md](architecture.md) | 全体構成・フォルダ構成・処理の流れ・各層の境界 |
| [lexer.md](lexer.md) | 字句解析の設計（前処理・トークン・助詞・文字列展開） |
| [parser.md](parser.md) | 構文解析とASTの設計（演算子優先順位・助詞による引数解決） |
| [ir-vm.md](ir-vm.md) | IR（命令列）とVMの設計、組み込み命令の呼び出し方 |
| [testing.md](testing.md) | テストの方針・テストランナー・互換fixtureの使い方 |
| [gonako-notes.md](gonako-notes.md) | 親言語gonakoで書くときの注意点（速度・文法の落とし穴） |
| [AGENTS.md](AGENTS.md) | AIエージェント向け作業規約の案（後でリポジトリ直下へ移す） |

## 読む順番

1. まず [plan.md](plan.md) で全体の段取りを掴む
2. [architecture.md](architecture.md) でフォルダとデータの流れを確認する
3. 作業する層（lexer / parser / ir-vm）のドキュメントを読む
4. コードを書く前に必ず [gonako-notes.md](gonako-notes.md) を読む（遅いコードを書きやすいため）
