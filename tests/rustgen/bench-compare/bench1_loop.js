function nibai(a) { return a * 2; }
let sum = 0;
for (let i = 0; i < 300000; i++) {
  sum += nibai(i) + 1;
}
console.log(sum);
