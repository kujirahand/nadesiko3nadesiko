#!/usr/bin/env python3
"""Rust生成コードの形のテスト（Issue #22）

出力の一致（run.sh）だけでは「速い生成形になっているか」は分からないため、
生成された Rust ソースに次の形が現れることを確かめる。

- 自己連結代入 `X = X & Y` が `X.push_str(...)` になること
- 比較・連結・文字数・表示など読み取り専用の文脈では `.clone()` が付かないこと

使い方: python3 tests/rustgen/shape_test.py
  要 gonako（PATH、無ければ ~/workspace/tools/bin/gonako）
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

GONAKO = os.environ.get("GONAKO") or shutil.which("gonako") or os.path.expanduser(
    "~/workspace/tools/bin/gonako")

failures = []


def generate(src_path):
    proc = subprocess.run(
        [GONAKO, "--longtime-error",
         os.path.join(ROOT, "src", "rustgen", "rustgen-main.nako3"), src_path],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(f"生成に失敗しました: {src_path}\n"
                           + proc.stderr.decode(errors="replace"))
    return proc.stdout.decode(errors="replace")


def check(label, cond, detail):
    if cond:
        print(f"OK {label}")
    else:
        failures.append(label)
        print(f"NG {label}: {detail}")


def main():
    # サンプル06: 自己連結・比較・文字数・表示だけを使うので clone は残らない
    code = generate(os.path.join(HERE, "samples", "06_borrow_pushstr.nako3"))
    check("sample06: push_str を含む", "push_str" in code,
          "自己連結代入が push_str になっていません")
    check("sample06: clone を含まない", ".clone()" not in code,
          "読み取り専用の文脈に clone が残っています")

    # bench2: 入力構築と単語の組み立てが push_str になり、C の比較に clone が付かない
    code = generate(os.path.join(
        HERE, "bench-compare", "bench2_lexer_shizuka.nako3"))
    check("bench2: 入力.push_str を含む", "入力.push_str" in code,
          "入力の自己連結が push_str になっていません")
    check("bench2: 単語.push_str を含む", "単語.push_str" in code,
          "単語の自己連結が push_str になっていません")
    check("bench2: C.clone() を含まない", "C.clone()" not in code,
          "比較での C の clone が残っています")
    # 値列.push(単語.clone()) のような所有権が要る clone は残ってよい。
    # 比較（== / !=）に clone が付いていないことだけを見る
    check("bench2: 比較に 単語.clone() が付かない",
          "単語.clone() ==" not in code and "単語.clone() !=" not in code,
          "比較での 単語 の clone が残っています")

    # サンプル07: 右側に代入先自身を含む連結は push_str 化しない（借用が競合するため）
    code = generate(os.path.join(HERE, "samples", "07_selfref_concat.nako3"))
    check("sample07: push_str を含まない", "push_str" not in code,
          "自己参照を含む連結が push_str 化されています")
    check("sample07: format! を含む", "format!" in code,
          "自己参照を含む連結が format! になっていません")

    # サンプル13: 辞書キー存在が型付き辞書では contains_key、Value では vhas になる
    code = generate(os.path.join(HERE, "samples", "13_builtins_dict_str.nako3"))
    check("sample13: contains_key を含む", ".contains_key(&(" in code,
          "型付き辞書のキー存在が contains_key になっていません")
    check("sample13: vhas を含む", ".vhas(&(" in code,
          "Value のキー存在が vhas になっていません")

    # サンプル14: 配列ポップが型付き配列では pop、辞書の値では get_mut 経由になる
    code = generate(os.path.join(HERE, "samples", "14_builtins_array.nako3"))
    check("sample14: pop を含む", ").pop().unwrap_or(" in code,
          "型付き配列のポップが pop になっていません")
    check("sample14: get_mut を含む", ".get_mut(&(" in code,
          "辞書の値への変更場所が get_mut になっていません")
    check("sample14: vpop を含む", ".vpop()" in code,
          "Value のポップが vpop になっていません")

    # サンプル17: JSONエンコード／デコードが Value のメソッド呼び出しになる
    code = generate(os.path.join(HERE, "samples", "17_json.nako3"))
    check("sample17: vjson_encode を含む", ").vjson_encode()" in code,
          "JSONエンコードが vjson_encode になっていません")
    check("sample17: vjson_decode を含む", "Value::vjson_decode(&(" in code,
          "JSONデコードが vjson_decode になっていません")

    # サンプル18: undefined が Value::Null になる
    code = generate(os.path.join(HERE, "samples", "18_undefined.nako3"))
    check("sample18: Value::Null を含む", "Value::Null" in code,
          "undefined が Value::Null になっていません")

    if failures:
        print(f"NG {len(failures)} 件")
        sys.exit(1)
    print("すべて OK")


if __name__ == "__main__":
    main()
