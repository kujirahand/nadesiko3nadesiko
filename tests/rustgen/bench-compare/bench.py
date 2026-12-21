#!/usr/bin/env python3
"""4者比較ベンチマーク: gonako / なでしこ静(Rust生成) / cnako3 / node.js

各課題について4者とも同じ計算・同じ出力になる実装を用意し、
まず出力が一致することを確かめてから、実行時間を複数回測って
中央値と最小値を出す。速くても出力が違えば無効（終了コード1）。

計測は「プロセス起動を含む1回の実行」の壁時計時間とCPU時間を測る。
参考として、空プログラムの実行時間（≒起動のみ）も測り、
差し引きの値も併記する。
なでしこ静は生成時間と rustc ビルド時間を別枠で記録し、
実行時間には含めない。

使い方: python3 tests/rustgen/bench-compare/bench.py
  要 gonako / cnako3 / node / rustc
  - gonako: PATH、無ければ ~/workspace/tools/bin/gonako を探す（環境変数 GONAKO で指定可）
  - cnako3: PATH、無ければ ~/workspace/tools/bench-compare/node_modules/.bin/cnako3 を探す
            （環境変数 CNAKO3 で指定可。入手は `npm install nadesiko3`）
"""
import os
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

# (課題名, 説明, インタプリタの計測回数, 高速な実装の計測回数)
BENCHES = [
    ("bench1_loop", "数値ループ（I64累積30万回、関数呼び出し込み）", 5, 15),
    ("bench2_lexer", "字句解析の縮小版（22,000字→トークン6,000個）", 5, 15),
    ("bench3_fib", "フィボナッチ再帰 fib(25)", 5, 15),
]


def find_tool(env_name, candidates):
    if os.environ.get(env_name):
        return os.environ[env_name]
    for c in candidates:
        if c and (shutil.which(c) if "/" not in c else os.path.exists(c)):
            return c if "/" in c else shutil.which(c)
    return None


GONAKO = find_tool("GONAKO", ["gonako", os.path.expanduser("~/workspace/tools/bin/gonako")])
CNAKO3 = find_tool("CNAKO3", ["cnako3", os.path.expanduser(
    "~/workspace/tools/bench-compare/node_modules/.bin/cnako3")])
NODE = find_tool("NODE", ["node"])
RUSTC = find_tool("RUSTC", ["rustc"])


def version_of(cmd):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        return p.stdout.decode(errors="replace").strip().splitlines()[0]
    except Exception as e:  # noqa: BLE001
        return f"(取得失敗: {e})"


def run_timed(cmd):
    """コマンドを1回実行し、(壁時計秒, 子プロセスのCPU秒, 標準出力) を返す。"""
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start_wall = time.perf_counter()
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    wall = time.perf_counter() - start_wall
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime + after.ru_stime) - (before.ru_utime + before.ru_stime)
    if proc.returncode != 0:
        raise RuntimeError(f"コマンドが失敗しました: {cmd}\n{proc.stderr.decode(errors='replace')}")
    return wall, cpu, proc.stdout


def measure(cmd, times):
    walls, cpus, out = [], [], b""
    for _ in range(times):
        wall, cpu, out = run_timed(cmd)
        walls.append(wall)
        cpus.append(cpu)
    if statistics.median(walls) < 0.05:
        # 速すぎて1回では測れない場合は、まとめて実行して1回分に直す
        batch = 100
        bw, bc, _ = [], [], b""
        for _ in range(5):
            wall, cpu, _ = run_timed(
                ["sh", "-c", f"for i in $(seq {batch}); do {' '.join(cmd)} > /dev/null; done"])
            bw.append(wall / batch)
            bc.append(cpu / batch)
        return bw, bc, out
    return walls, cpus, out


def med_min(values):
    return statistics.median(values), min(values)


def main():
    missing = [n for n, v in [("gonako", GONAKO), ("cnako3", CNAKO3),
                              ("node", NODE), ("rustc", RUSTC)] if not v]
    if missing:
        print(f"未計測: 次のツールが見つかりません: {', '.join(missing)}")
        print("（README.md の『ツールの用意』を参照）")
        sys.exit(2)
    print("# 4者比較ベンチマーク")
    print(f"- gonako : {version_of([GONAKO, '--version'])}  ({GONAKO})")
    print(f"- cnako3 : {version_of([CNAKO3, '--version'])}  ({CNAKO3})")
    print(f"- node   : {version_of([NODE, '--version'])}  ({NODE})")
    print(f"- rustc  : {version_of([RUSTC, '--version'])}  ({RUSTC})")
    print()

    tmp = tempfile.mkdtemp(prefix="bench-compare-")

    # 起動のみ（空プログラム）の時間を測る
    empty_rs = os.path.join(tmp, "empty.rs")
    with open(empty_rs, "w", encoding="utf-8") as f:
        f.write("fn main() {}\n")
    empty_exe = os.path.join(tmp, "empty")
    run_timed([RUSTC, "-O", "-o", empty_exe, empty_rs])
    baselines = {}
    for label, cmd in [
        ("gonako", [GONAKO, "--longtime-error", os.path.join(HERE, "empty.nako3")]),
        ("cnako3", [CNAKO3, os.path.join(HERE, "empty.nako3")]),
        ("node.js", [NODE, os.path.join(HERE, "empty.js")]),
        ("なでしこ静", [empty_exe]),
    ]:
        walls, _, _ = measure(cmd, 15)
        baselines[label] = statistics.median(walls)
    print("起動のみ（空プログラム、壁時計中央値）: " +
          " / ".join(f"{k} {v:.3f}s" for k, v in baselines.items()))
    print()

    for name, desc, slow_times, fast_times in BENCHES:
        plain = os.path.join(HERE, f"{name}.nako3")
        shizuka_src = os.path.join(HERE, f"{name}_shizuka.nako3")
        js = os.path.join(HERE, f"{name}.js")
        rs = os.path.join(tmp, f"{name}.rs")
        exe = os.path.join(tmp, name)
        print(f"## {name}: {desc}")

        # なでしこ静: 生成とビルド（実行時間には含めない）
        gen_walls, gen_cpus, gen_out = [], [], b""
        for _ in range(3):
            w, c, gen_out = run_timed(
                [GONAKO, "--longtime-error",
                 os.path.join(ROOT, "src", "rustgen", "rustgen-main.nako3"), shizuka_src])
            gen_walls.append(w)
            gen_cpus.append(c)
        with open(rs, "wb") as f:
            f.write(gen_out)
        build_walls, build_cpus = [], []
        for _ in range(3):
            w, c, _ = run_timed([RUSTC, "-O", "-o", exe, rs])
            build_walls.append(w)
            build_cpus.append(c)
        print(f"  静の生成: 壁時計中央値 {statistics.median(gen_walls):.3f}s"
              f" / rustcビルド: 壁時計中央値 {statistics.median(build_walls):.3f}s（実行時間に含めない）")

        runners = [
            ("gonako", [GONAKO, "--longtime-error", plain], slow_times),
            ("なでしこ静", [exe], fast_times),
            ("cnako3", [CNAKO3, plain], slow_times),
            ("node.js", [NODE, js], fast_times),
        ]
        results = {}
        expected = None
        for label, cmd, times in runners:
            walls, cpus, out = measure(cmd, times)
            text = out.decode(errors="replace").strip()
            if expected is None:
                expected = text
            elif text != expected:
                print(f"  !! 出力が一致しません（{label}）")
                print(f"    期待: {expected!r}")
                print(f"    実際: {text!r}")
                sys.exit(1)
            results[label] = (walls, cpus)
        print(f"  出力一致: {expected!r}")
        node_med = med_min(results["node.js"][0])[0]
        print(f"  | 実装 | 壁時計 中央値 | 壁時計 最小 | CPU 中央値 | 起動差し引き(参考) | node.js=1 |")
        print(f"  | --- | ---: | ---: | ---: | ---: | ---: |")
        for label, _, _ in runners:
            walls, cpus = results[label]
            med, mn = med_min(walls)
            cpu_med = statistics.median(cpus)
            net = max(med - baselines[label], 0.0)
            print(f"  | {label} | {med:.3f}s | {mn:.3f}s | {cpu_med:.3f}s | {net:.3f}s | {med / node_med:.2f} |")
        print()
    print("done")


if __name__ == "__main__":
    main()
