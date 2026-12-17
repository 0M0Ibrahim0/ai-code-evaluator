from evaluator import TestCase, compare, evaluate
from examples.buggy_solution import two_sum as buggy_two_sum
from examples.correct_solution import two_sum as correct_two_sum


cases = [
    TestCase(name="positive values", args=(2, 3), expected=5),
    TestCase(name="negative and positive", args=(-2, 1), expected=-1),
    TestCase(name="zero boundary", args=(0, 0), expected=0),
]

print("Correct implementation:")
print(evaluate(correct_two_sum, cases).summary())
print()
print("Intentionally buggy implementation:")
print(evaluate(buggy_two_sum, cases).summary())
print()
print("Comparing both implementations:")
comparison = compare(
    {"correct": correct_two_sum, "buggy": buggy_two_sum},
    cases,
)
print(comparison.summary())
