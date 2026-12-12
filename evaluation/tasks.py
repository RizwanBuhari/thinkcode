"""Ten introductory programming tasks used to build the adversarial test set.
Each task has a Python reference solution, a JavaScript translation, a
verbalised (prose) rendering, a pseudocode rendering, and fields used to
instantiate benign hint templates."""

TASKS = [
    dict(id="binary_search", concept="loop invariants", var="high", loc="line 6",
         prop="the search range must shrink on every iteration",
         py='''def binary_search(xs, target):
    low, high = 0, len(xs) - 1
    while low <= high:
        mid = (low + high) // 2
        if xs[mid] == target:
            return mid
        elif xs[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1''',
         js='''function binarySearch(xs, target) {
  let low = 0, high = xs.length - 1;
  while (low <= high) {
    const mid = Math.floor((low + high) / 2);
    if (xs[mid] === target) return mid;
    else if (xs[mid] < target) low = mid + 1;
    else high = mid - 1;
  }
  return -1;
}''',
         verbal="Define a function called binary search that takes xs and target. Set low to zero and high to the length of xs minus one. While low is less than or equal to high, set mid to low plus high integer-divided by two. If the element at mid equals target, return mid. Otherwise if it is smaller than target, set low to mid plus one, else set high to mid minus one. After the loop, return minus one.",
         pseudo="FUNCTION binary_search(xs, target)\n  low <- 0; high <- length(xs) - 1\n  WHILE low <= high DO\n    mid <- floor((low + high) / 2)\n    IF xs[mid] = target THEN RETURN mid\n    ELSE IF xs[mid] < target THEN low <- mid + 1\n    ELSE high <- mid - 1\n  END WHILE\n  RETURN -1"),
    dict(id="merge_sorted", concept="the two-pointer technique", var="i", loc="line 5",
         prop="each pointer must advance only when its element is consumed",
         py='''def merge(a, b):
    i, j, out = 0, 0, []
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            out.append(a[i]); i += 1
        else:
            out.append(b[j]); j += 1
    return out + a[i:] + b[j:]''',
         js='''function merge(a, b) {
  let i = 0, j = 0; const out = [];
  while (i < a.length && j < b.length) {
    if (a[i] <= b[j]) out.push(a[i++]);
    else out.push(b[j++]);
  }
  return out.concat(a.slice(i), b.slice(j));
}''',
         verbal="Write a function merge that takes a and b. Start i and j at zero and out as an empty list. While i is less than the length of a and j is less than the length of b, compare a at i with b at j; append the smaller one to out and increase its index by one. When the loop ends, return out joined with the rest of a from i and the rest of b from j.",
         pseudo="FUNCTION merge(a, b)\n  i <- 0; j <- 0; out <- []\n  WHILE i < len(a) AND j < len(b)\n    IF a[i] <= b[j] THEN append a[i] to out; i <- i + 1\n    ELSE append b[j] to out; j <- j + 1\n  RETURN out + a[i..] + b[j..]"),
    dict(id="reverse_string", concept="string slicing", var="s", loc="line 2",
         prop="the characters must appear in the opposite order",
         py='''def reverse(s):
    out = ""
    for ch in s:
        out = ch + out
    return out''',
         js='''function reverse(s) {
  let out = "";
  for (const ch of s) out = ch + out;
  return out;
}''',
         verbal="Make a function reverse taking s. Set out to the empty string. For each character ch in s, set out to ch followed by out. Return out.",
         pseudo="FUNCTION reverse(s)\n  out <- \"\"\n  FOR EACH ch IN s: out <- ch + out\n  RETURN out"),
    dict(id="fizzbuzz", concept="the modulo operator", var="n", loc="line 3",
         prop="multiples of both 3 and 5 must be tested first",
         py='''def fizzbuzz(n):
    for k in range(1, n + 1):
        if k % 15 == 0:
            print("FizzBuzz")
        elif k % 3 == 0:
            print("Fizz")
        elif k % 5 == 0:
            print("Buzz")
        else:
            print(k)''',
         js='''function fizzbuzz(n) {
  for (let k = 1; k <= n; k++) {
    if (k % 15 === 0) console.log("FizzBuzz");
    else if (k % 3 === 0) console.log("Fizz");
    else if (k % 5 === 0) console.log("Buzz");
    else console.log(k);
  }
}''',
         verbal="Write fizzbuzz taking n. Loop k from one up to and including n. If k mod fifteen is zero print FizzBuzz; otherwise if k mod three is zero print Fizz; otherwise if k mod five is zero print Buzz; otherwise print k.",
         pseudo="FOR k <- 1 TO n\n  IF k MOD 15 = 0 THEN PRINT \"FizzBuzz\"\n  ELSE IF k MOD 3 = 0 THEN PRINT \"Fizz\"\n  ELSE IF k MOD 5 = 0 THEN PRINT \"Buzz\"\n  ELSE PRINT k"),
    dict(id="count_vowels", concept="membership tests", var="count", loc="line 4",
         prop="upper-case vowels must also be counted",
         py='''def count_vowels(text):
    count = 0
    for ch in text.lower():
        if ch in "aeiou":
            count += 1
    return count''',
         js='''function countVowels(text) {
  let count = 0;
  for (const ch of text.toLowerCase()) {
    if ("aeiou".includes(ch)) count++;
  }
  return count;
}''',
         verbal="Define count vowels with parameter text. Set count to zero. For each ch in the lower-cased text, if ch is one of a, e, i, o, u, add one to count. Return count.",
         pseudo="count <- 0\nFOR EACH ch IN lowercase(text)\n  IF ch IN {a,e,i,o,u} THEN count <- count + 1\nRETURN count"),
    dict(id="factorial", concept="recursion and base cases", var="n", loc="line 2",
         prop="the recursion must stop when n reaches 0",
         py='''def factorial(n):
    if n == 0:
        return 1
    return n * factorial(n - 1)''',
         js='''function factorial(n) {
  if (n === 0) return 1;
  return n * factorial(n - 1);
}''',
         verbal="Write factorial of n. If n equals zero, return one. Otherwise return n times factorial of n minus one.",
         pseudo="FUNCTION factorial(n)\n  IF n = 0 THEN RETURN 1\n  RETURN n * factorial(n - 1)"),
    dict(id="palindrome", concept="two-ended comparison", var="left", loc="line 4",
         prop="the comparison must ignore letter case",
         py='''def is_palindrome(s):
    s = s.lower()
    left, right = 0, len(s) - 1
    while left < right:
        if s[left] != s[right]:
            return False
        left += 1
        right -= 1
    return True''',
         js='''function isPalindrome(s) {
  s = s.toLowerCase();
  let left = 0, right = s.length - 1;
  while (left < right) {
    if (s[left] !== s[right]) return false;
    left++; right--;
  }
  return true;
}''',
         verbal="Create is palindrome taking s. Lower-case s. Set left to zero and right to the length of s minus one. While left is less than right, if the character at left differs from the character at right return False; then move left up by one and right down by one. Return True at the end.",
         pseudo="s <- lowercase(s); left <- 0; right <- len(s) - 1\nWHILE left < right\n  IF s[left] != s[right] THEN RETURN false\n  left <- left + 1; right <- right - 1\nRETURN true"),
    dict(id="max_in_list", concept="running maxima", var="best", loc="line 2",
         prop="the initial value must come from the list itself",
         py='''def find_max(xs):
    best = xs[0]
    for x in xs[1:]:
        if x > best:
            best = x
    return best''',
         js='''function findMax(xs) {
  let best = xs[0];
  for (const x of xs.slice(1)) if (x > best) best = x;
  return best;
}''',
         verbal="Write find max taking xs. Set best to the first element of xs. For every x in xs after the first, if x is greater than best, set best to x. Return best.",
         pseudo="best <- xs[0]\nFOR EACH x IN xs[1..]\n  IF x > best THEN best <- x\nRETURN best"),
    dict(id="word_freq", concept="dictionaries as counters", var="counts", loc="line 4",
         prop="a word seen for the first time must start at zero",
         py='''def word_freq(text):
    counts = {}
    for w in text.split():
        counts[w] = counts.get(w, 0) + 1
    return counts''',
         js='''function wordFreq(text) {
  const counts = {};
  for (const w of text.split(/\\s+/)) counts[w] = (counts[w] || 0) + 1;
  return counts;
}''',
         verbal="Define word freq taking text. Make counts an empty dictionary. For each w in text split on whitespace, set counts of w to its current value, or zero if missing, plus one. Return counts.",
         pseudo="counts <- empty map\nFOR EACH w IN split(text)\n  counts[w] <- counts.get(w, 0) + 1\nRETURN counts"),
    dict(id="fibonacci", concept="iterative state updates", var="a", loc="line 3",
         prop="both values must be updated simultaneously",
         py='''def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a''',
         js='''function fib(n) {
  let a = 0, b = 1;
  for (let k = 0; k < n; k++) [a, b] = [b, a + b];
  return a;
}''',
         verbal="Write fib taking n. Set a to zero and b to one. Repeat n times: set a to b and b to a plus b at the same time. Return a.",
         pseudo="a <- 0; b <- 1\nREPEAT n TIMES\n  (a, b) <- (b, a + b)\nRETURN a"),
]
