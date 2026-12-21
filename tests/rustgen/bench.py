#!/usr/bin/env python3
"""なでしこ静 Rust生成の試作ベンチマーク。

各ベンチプログラムについて、まず nnako（gonako上のVM）実行と
Rust生成→rustcビルド→実行の出力が一致することを確かめ、
そのうえで実行時間を複数回測って中央値と最小値を出す。
生成時間と rustc のビルド時間も測る。

使い方: python3 tests/rustgen/bench.py
  要 gonako / rustc（PATH にあること）
"""
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BENCHES = [
    ("bench1_loop", 5, 15),
    ("bench2_lexer", 7, 15),
]


def run_timed(cmd):
    """コマンドを1回実行し、(壁時計秒, 子プロセスのCPU秒, 標準出力) を返す。"""
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start_wall = time.perf_counter()
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    wall = time.perf_counter() - start_wall
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime + after.ru_stime) - (before.ru_utime + before.ru_stime)
    return wall, cpu, proc.stdout


def measure(cmd, times):
    walls = []
    cpus = []
    out = b""
    for _ in range(times):
        wall, cpu, out = run_timed(cmd)
        walls.append(wall)
        cpus.append(cpu)
    return walls, cpus, out


def fmt(walls, cpus):
    return (f"壁時計 中央値 {statistics.median(walls):.3f}s / 最小 {min(walls):.3f}s"
            f" | CPU 中央値 {statistics.median(cpus):.3f}s / 最小 {min(cpus):.3f}s")


def main():
    tmp = tempfile.mkdtemp(prefix="rustgen-bench-")
    for name, nnako_times, rust_times in BENCHES:
        src = os.path.join(ROOT, "tests", "rustgen", "bench", f"{name}.nako3")
        rs = os.path.join(tmp, f"{name}.rs")
        exe = os.path.join(tmp, name)
        print(f"== {name}")
        # 生成
        gen_walls, gen_cpus, gen_out = measure(
            ["gonako", "--longtime-error",
             os.path.join(ROOT, "src", "rustgen", "rustgen-main.nako3"), src], 3)
        with open(rs, "wb") as f:
            f.write(gen_out)
        print(f"  生成 (gonako上で生成器を実行): {fmt(gen_walls, gen_cpus)}")
        # ビルド
        build_walls, build_cpus, _ = measure(["rustc", "-O", "-o", exe, rs], 3)
        print(f"  rustc ビルド: {fmt(build_walls, build_cpus)}")
        # 実行の一致確認と計測
        nnako_walls, nnako_cpus, nnako_out = measure(
            [os.path.join(ROOT, "bin", "nnako"), "run", src], nnako_times)
        rust_walls, rust_cpus, rust_out = measure([exe], rust_times)
        if nnako_out != rust_out:
            print("  !! 出力が一致しません")
            print(f"    nnako: {nnako_out!r}")
            print(f"    rust : {rust_out!r}")
            sys.exit(1)
        print(f"  出力一致: {nnako_out.decode().strip()!r}")
        print(f"  nnako実行 ({nnako_times}回): {fmt(nnako_walls, nnako_cpus)}")
        print(f"  rust実行  ({rust_times}回): {fmt(rust_walls, rust_cpus)}")
        if statistics.median(rust_walls) < 0.05:
            # 速すぎて1回では測れない場合は、まとめて実行して1回分に直す
            batch = 100
            batch_walls, batch_cpus, _ = measure(
                ["sh", "-c", f"for i in $(seq {batch}); do {exe} > /dev/null; done"], 5)
            per_walls = [w / batch for w in batch_walls]
            per_cpus = [c / batch for c in batch_cpus]
            print(f"  rust実行  ({batch}回まとめ x5): {fmt(per_walls, per_cpus)}")
            rust_walls = per_walls
        med_n = statistics.median(nnako_walls)
        med_r = statistics.median(rust_walls)
        print(f"  速度比 (中央値): {med_n / med_r:.1f} 倍")
    print("done")


if __name__ == "__main__":
    main()
