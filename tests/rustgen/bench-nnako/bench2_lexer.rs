// 手書きのネイティブ Rust: bench2_lexer.nako3 と同じ計算・同じ出力
// （字句解析の縮小版。22,000字を1字ずつ見て、空白で単語に切り、
//   数字だけの単語かどうかを数える。トークンは種類と値の並行配列で持つ）
fn main() {
    let mut input = String::new();
    for _ in 0..2000 {
        input.push_str("abc 123 x9 ");
    }
    let parts: Vec<char> = input.chars().collect();

    let mut kinds: Vec<i64> = Vec::new();
    let mut values: Vec<String> = Vec::new();
    let mut word = String::new();
    let mut is_number: i64 = 1;
    for c in &parts {
        if *c == ' ' {
            if !word.is_empty() {
                kinds.push(is_number);
                values.push(word.clone());
                word.clear();
            }
        } else {
            if word.is_empty() {
                is_number = 1;
            }
            if *c < '0' || *c > '9' {
                is_number = 0;
            }
            word.push(*c);
        }
    }

    let mut number_count: i64 = 0;
    let mut total_chars: i64 = 0;
    for j in 0..kinds.len() {
        if kinds[j] == 1 {
            number_count += 1;
        }
        total_chars += values[j].chars().count() as i64;
    }
    println!("{}", kinds.len());
    println!("{}", number_count);
    println!("{}", total_chars);
}
