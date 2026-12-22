// 手書きのネイティブ Rust: bench3_fib.nako3 と同じ計算・同じ出力
// （フィボナッチ再帰 fib(25)）
fn fib(n: i64) -> i64 {
    if n < 2 {
        n
    } else {
        fib(n - 1) + fib(n - 2)
    }
}

fn main() {
    println!("{}", fib(25));
}
