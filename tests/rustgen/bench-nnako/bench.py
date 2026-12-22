#!/usr/bin/env python3
"""生成 nnako の実行速度ベンチマーク: gonako / 生成 nnako / nnako on gonako / 手書き Rust

なでしこのプログラム（題材は ../bench-compare/ の *.nako3 をそのまま使う）を
4つの実行方法で動かし、時間を比べる。

| 実装 | 実体 |
| --- | --- |
| gonako | nadesiko3go（Go実装のなでしこ3インタプリタ）が題材を直接実行 |
| 生成 nnako | rustgen で生成し rustc -O でビルドした Rust 製インタプリタが題材を実行 |
| nnako on gonako（参考） | gonako の上で nnako（src/main.nako3）を解釈実行し、その nnako が題材を実行（二重解釈） |
| 手書き Rust | 題材と同じ計算を人が素直に書いた Rust を rustc -O でビルド（上限の目安） |

注意: 「生成 nnako」はインタプリタの実行速度であり、bench-compare の
「なでしこ静」（題材そのものを Rust に生成する方式）とは別物である。

各題材について4者とも出力が一致することを確かめてから、実行時間を
複数回測って中央値と最小値を出す。速くても出力が違えば無効（終了コード1）。
計測は「プロセス起動を含む1回の実行」の壁時計時間とCPU時間を測る。
参考として、空プログラムの実行時間（≒起動のみ）も測り、差し引きも併記する。
生成 nnako の生成時間と rustc ビルド時間は別枠で記録し、実行時間には含めない。

使い方: python3 tests/rustgen/bench-nnako/bench.py
  要 gonako / rustc
  - gonako: PATH、無ければ ~/workspace/tools/bin/gonako を探す（環境変数 GONAKO で指定可）
  - 生成 nnako: 既定では docs/rustgen.md のブートストラップ手順どおりに
    一時フォルダへ生成・ビルドする。環境変数 NNAKO_GEN で既存バイナリを指定もできる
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
COMPARE = os.path.abspath(os.path.join(HERE, "..", "bench-compare"))

# (課題名, 説明, 計測回数)  ※ nnako on gonako は遅いため回数を分ける
BENCHES = [
    ("bench1_loop", "数値ループ（I64累積30万回、関数呼び出し込み）"),
    ("bench2_lexer", "字句解析の縮小版（22,000字→トークン6,000個）"),
    ("bench3_fib", "フィボナッチ再帰 fib(25)"),
]
TIMES = {"gonako": 5, "生成 nnako": 5, "nnako on gonako": 5, "手書き Rust": 15}


def find_tool(env_name, candidates):
    if os.environ.get(env_name):
        return os.environ[env_name]
    for c in candidates:
        if c and (shutil.which(c) if "/" not in c else os.path.exists(c)):
            return c if "/" in c else shutil.which(c)
    return None


GONAKO = find_tool("GONAKO", ["gonako", os.path.expanduser("~/workspace/tools/bin/gonako")])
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
        bw, bc = [], []
        for _ in range(5):
            wall, cpu, _ = run_timed(
                ["sh", "-c", f"for i in $(seq {batch}); do {' '.join(cmd)} > /dev/null; done"])
            bw.append(wall / batch)
            bc.append(cpu / batch)
        return bw, bc, out
    return walls, cpus, out


def med_min(values):
    return statistics.median(values), min(values)


def build_generated_nnako(tmp):
    """docs/rustgen.md の手順で生成 nnako をビルドし、(バイナリ, 生成秒, ビルド秒) を返す。"""
    if os.environ.get("NNAKO_GEN"):
        return os.environ["NNAKO_GEN"], 0.0, 0.0
    rustgen_src = os.path.join(ROOT, "src", "rustgen", "rustgen-main.nako3")
    main_src = os.path.join(ROOT, "src", "main.nako3")
    # 1. 初代: gonako で rustgen 自身を生成してビルドする
    gen1_w, _, gen1_out = run_timed([GONAKO, "--longtime-error", rustgen_src, rustgen_src])
    rustgen1_rs = os.path.join(tmp, "rustgen1.rs")
    with open(rustgen1_rs, "wb") as f:
        f.write(gen1_out)
    build1_w, _, _ = run_timed([RUSTC, "-O", "-o", os.path.join(tmp, "rustgen1"), rustgen1_rs])
    # 2. 生成した rustgen で nnako を生成してビルドする
    gen2_w, _, gen2_out = run_timed([os.path.join(tmp, "rustgen1"), main_src])
    nnako_rs = os.path.join(tmp, "nnako.rs")
    with open(nnako_rs, "wb") as f:
        f.write(gen2_out)
    nnako_bin = os.path.join(tmp, "nnako-gen")
    build2_w, _, _ = run_timed([RUSTC, "-O", "-o", nnako_bin, nnako_rs])
    return nnako_bin, gen1_w + gen2_w, build1_w + build2_w


def main():
    missing = [n for n, v in [("gonako", GONAKO), ("rustc", RUSTC)] if not v]
    if missing:
        print(f"未計測: 次のツールが見つかりません: {', '.join(missing)}")
        sys.exit(2)
    print("# 生成 nnako の実行速度ベンチマーク")
    print(f"- gonako : {version_of([GONAKO, '--version'])}  ({GONAKO})")
    print(f"- rustc  : {version_of([RUSTC, '--version'])}")
    print()

    tmp = tempfile.mkdtemp(prefix="bench-nnako-")

    nnako_bin, gen_sec, build_sec = build_generated_nnako(tmp)
    print(f"生成 nnako の用意: 生成 壁時計 {gen_sec:.3f}s / rustcビルド {build_sec:.3f}s"
          "（実行時間に含めない）")
    print(f"- 生成 nnako : {version_of([nnako_bin, 'version'])}  ({nnako_bin})")
    print()

    # 手書き Rust をビルドする
    rust_exes = {}
    for name, _ in BENCHES:
        exe = os.path.join(tmp, f"{name}_rs")
        run_timed([RUSTC, "-O", "-o", exe, os.path.join(HERE, f"{name}.rs")])
        rust_exes[name] = exe
    empty_rs = os.path.join(tmp, "empty.rs")
    with open(empty_rs, "w", encoding="utf-8") as f:
        f.write("fn main() {}\n")
    empty_exe = os.path.join(tmp, "empty")
    run_timed([RUSTC, "-O", "-o", empty_exe, empty_rs])

    empty_nako = os.path.join(COMPARE, "empty.nako3")
    main_nako = os.path.join(ROOT, "src", "main.nako3")

    def runners(subject):
        return [
            ("gonako", [GONAKO, "--longtime-error", subject]),
            ("生成 nnako", [nnako_bin, "run", subject]),
            ("nnako on gonako", [GONAKO, "--longtime-error", main_nako, "run", subject]),
            ("手書き Rust", [rust_exes[os.path.basename(subject).replace(".nako3", "")]]),
        ]

    # 起動のみ（空プログラム）の時間を測る
    baselines = {}
    for label, cmd in [
        ("gonako", [GONAKO, "--longtime-error", empty_nako]),
        ("生成 nnako", [nnako_bin, "run", empty_nako]),
        ("nnako on gonako", [GONAKO, "--longtime-error", main_nako, "run", empty_nako]),
        ("手書き Rust", [empty_exe]),
    ]:
        walls, _, _ = measure(cmd, 5)
        baselines[label] = statistics.median(walls)
    print("起動のみ（空プログラム、壁時計中央値）: " +
          " / ".join(f"{k} {v:.3f}s" for k, v in baselines.items()))
    print()

    for name, desc in BENCHES:
        subject = os.path.join(COMPARE, f"{name}.nako3")
        print(f"## {name}: {desc}")
        results = {}
        expected = None
        for label, cmd in runners(subject):
            walls, cpus, out = measure(cmd, TIMES[label])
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
        gonako_med = med_min(results["gonako"][0])[0]
        print(f"  | 実装 | 壁時計 中央値 | 壁時計 最小 | CPU 中央値 | 起動差し引き(参考) | gonako=1 |")
        print(f"  | --- | ---: | ---: | ---: | ---: | ---: |")
        for label, _ in runners(subject):
            walls, cpus = results[label]
            med, mn = med_min(walls)
            cpu_med = statistics.median(cpus)
            net = max(med - baselines[label], 0.0)
            print(f"  | {label} | {med:.3f}s | {mn:.3f}s | {cpu_med:.3f}s | {net:.3f}s | {med / gonako_med:.2f} |")
        print()
    print("done")


if __name__ == "__main__":
    main()
