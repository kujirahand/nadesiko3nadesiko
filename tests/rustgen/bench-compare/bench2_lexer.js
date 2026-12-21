let input = "";
for (let k = 0; k < 2000; k++) {
  input += "abc 123 x9 ";
}
const parts = [...input];
const kinds = [];
const values = [];
let word = "";
let isNum = 1;
for (let i = 0; i < parts.length; i++) {
  const c = parts[i];
  if (c === " ") {
    if (word !== "") {
      kinds.push(isNum);
      values.push(word);
      word = "";
    }
  } else {
    if (word === "") { isNum = 1; }
    if (c < "0" || c > "9") { isNum = 0; }
    word += c;
  }
}
let numCount = 0;
let lenTotal = 0;
for (let j = 0; j < kinds.length; j++) {
  if (kinds[j] === 1) { numCount += 1; }
  lenTotal += [...values[j]].length;
}
console.log(kinds.length);
console.log(numCount);
console.log(lenTotal);
