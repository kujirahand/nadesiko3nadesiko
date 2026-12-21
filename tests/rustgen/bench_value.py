#!/usr/bin/env python3
"""なでしこ静 Rust生成の「型なし変数 → Value」試作ベンチマーク（Issue #23）。

型なし版の課題（数値ループ／文字列処理）について、4つの実行方法を比べる。
  - nnako      : ./bin/nnako run（gonako上のVM）
  - gonako     : gonako で直接実行
  - 型付き生成 : 型注釈版の課題を Rust生成 → rustc → 実行
  - 型なし生成 : 型なし版の課題を Rust生成（Value）→ rustc → 実行

まず生成結果の出力が、そのソースを nnako で実行した出力と一致することを
確かめてから（速くても出力が違えば無効、終了コード1）、実行時間を
複数回測って中央値と最小値を出す。
計測はプロセス起動を含む1回の実行の壁時計時間。
型付き版は bench-compare の静版（同じプログラムに型注釈を付けたもの）で、
型なし版と同じ計算・同じ出力になる。

使い方: python3 tests/rustgen/bench_value.py
  要 gonako / rustc（PATH にあること）
"""
import os
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# (課題名, 型なし版ソース, 型付き版ソース, インタプリタ計測回数, ネイティブ計測回数)
BENCHES = [
    ("bench1_value_loop",
     "tests/rustgen/bench-value/bench1_value_loop.nako3",
     "tests/rustgen/bench-compare/bench1_loop_shizuka.nako3", 5, 15),
    ("bench2_value_str",
     "tests/rustgen/bench-value/bench2_value_str.nako3",
     "tests/rustgen/bench-compare/bench2_lexer_shizuka.nako3", 5, 15),
]


def run_timed(cmd):
    """コマンドを1回実行し、(壁時計秒, 標準出力) を返す。"""
    start = time.perf_counter()
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    wall = time.perf_counter() - start
    if proc.returncode != 0:
        raise RuntimeError(
            f"コマンドが失敗しました: {cmd}\n{proc.stderr.decode(errors='replace')}")
    return wall, proc.stdout


def measure(cmd, times):
    walls, out = [], b""
    for _ in range(times):
        wall, out = run_timed(cmd)
        walls.append(wall)
    return walls, out


def fmt(walls):
    return f"中央値 {statistics.median(walls):.3f}s / 最小 {min(walls):.3f}s"


def gen_and_build(src, tmp, name):
    """Rust生成して rustc でビルドし、実行ファイルのパスを返す。"""
    rs = os.path.join(tmp, f"{name}.rs")
    exe = os.path.join(tmp, name)
    with open(rs, "wb") as f:
        proc = subprocess.run(
            ["gonako", "--longtime-error", "src/rustgen/rustgen-main.nako3", src],
            stdout=f, stderr=subprocess.PIPE, cwd=ROOT)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Rust生成に失敗しました: {src}\n{proc.stderr.decode(errors='replace')}")
    proc = subprocess.run(["rustc", "-O", "-o", exe, rs],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(
            f"rustc に失敗しました: {rs}\n{proc.stderr.decode(errors='replace')}")
    return exe


def main():
    tmp = tempfile.mkdtemp(prefix="rustgen-bench-value-")
    ng = 0
    for name, untyped_src, typed_src, n_interp, n_native in BENCHES:
        print(f"== {name}")
        untyped = os.path.join(ROOT, untyped_src)
        typed = os.path.join(ROOT, typed_src)
        exe_value = gen_and_build(untyped, tmp, f"{name}_value")
        exe_typed = gen_and_build(typed, tmp, f"{name}_typed")

        # 型付き版の参照出力は、そのソース自身の nnako 実行で取る
        _, out_typed_ref = measure(["./bin/nnako", "run", typed], 1)

        results = []
        w, out_ref = measure(["./bin/nnako", "run", untyped], n_interp)
        results.append(("nnako", w, out_ref, out_ref))
        w, out = measure(["gonako", "--longtime-error", untyped], n_interp)
        results.append(("gonako", w, out, out_ref))
        w, out = measure([exe_typed], n_native)
        results.append(("型付き生成", w, out, out_typed_ref))
        w, out = measure([exe_value], n_native)
        results.append(("型なし生成(Value)", w, out, out_ref))

        for label, walls, out, ref in results:
            mark = "OK" if out == ref else "NG(出力不一致)"
            if out != ref:
                ng += 1
            print(f"  {label:18s} {fmt(walls)}  {mark}")
    if ng:
        print(f"出力不一致が {ng} 件あります")
        return 1
    print("全員の出力が一致しました")
    return 0


if __name__ == "__main__":
    sys.exit(main())
