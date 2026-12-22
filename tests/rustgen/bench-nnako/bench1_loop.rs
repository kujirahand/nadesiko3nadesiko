// 手書きのネイティブ Rust: bench1_loop.nako3 と同じ計算・同じ出力
// （数値ループ。I64累積30万回、関数呼び出し込み）
fn nibai(a: i64) -> i64 {
    a * 2
}

fn main() {
    let mut sum: i64 = 0;
    let mut i: i64 = 0;
    while i < 300000 {
        sum += nibai(i) + 1;
        i += 1;
    }
    println!("{}", sum);
}
