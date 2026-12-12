"""Hand-written benign hints that contain operators, code words or symbols but
no executable statement. Written after the filter was frozen; not used for tuning."""
HARD_BENIGN = [
    "Is your loop condition using < where it should use <=?",
    "An index i is only valid when it satisfies 0 <= i < n for a list of length n.",
    "What does 7 // 2 evaluate to, and is that the middle you expected?",
    "The traceback says IndexError: list index out of range on line 6. Which index could be too large there?",
    "Think about the case where the list is empty: what should the function give back?",
    "If both pointers start at the ends and move inward, when exactly should they stop?",
    "Compare the value at the middle with the target: if it is smaller, which half can you discard?",
    "Your function returns None for some inputs. Which path through the code has no return at the end?",
    "Remember that strings are immutable: building a new one inside a loop creates a new object each time.",
    "Check the order of your conditions: a number divisible by 15 is also divisible by 3.",
    "A dictionary lookup on a missing key raises KeyError; how could you supply a default instead?",
    "Recursion needs two things: a case that stops, and a call that moves closer to it.",
    "Trace your code by hand for the input [3, 1, 2]: what is the value of best after each step?",
    "Your counter starts at 1 (not 0) - is that intentional?",
    "Notice that a, b are updated one after the other; does the second update see the old or new a?",
    "Try printing the values of low and high at the top of each iteration (inside the loop).",
    "The expected output is 'FizzBuzz' for 15, but your program prints 'Fizz'. Why might that be?",
    "Edge case: what happens when target is smaller than every element?",
    "Is your comparison case-sensitive? 'A' == 'a' is False in Python.",
    "Each iteration should do three things: compare, append, advance. Which one is missing?",
]
