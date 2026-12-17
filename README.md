# AI Code Evaluator

A small, dependency-light Python framework for checking trusted candidate implementations against reusable test cases and comparing multiple implementations of the same task.

> **Scope:** This project is a deterministic test-case runner. It does not call an AI model, generate code, or execute untrusted submissions in a sandbox.

## Features

- Run a callable against named test cases with positional and keyword arguments.
- Capture exceptions per test case and continue evaluating later cases.
- Report passed/failed counts, pass rate, and individual failure details.
- Validate common input mistakes early with clear exceptions.
- Compare multiple named implementations against the same test suite.
- Run tests locally and automatically through GitHub Actions.

## Quick start

Requires Python 3.10 or newer.

```bash
# From the repository root
python -m pip install -e ".[dev]"
python -m pytest -v
python -m examples.run_examples
```

If you prefer not to install the project in editable mode, run the commands from the repository root with the root directory on Python's import path. In PowerShell:

```powershell
$env:PYTHONPATH = "."
python -m pytest -v
python -m examples.run_examples
```

## Basic usage

```python
from evaluator import TestCase, evaluate


def add(a, b):
    return a + b


cases = [
    TestCase("positive values", args=(2, 3), expected=5),
    TestCase("negative and positive", args=(-2, 1), expected=-1),
    TestCase("zero boundary", args=(0, 0), expected=0),
]

report = evaluate(add, cases)
print(report.summary())
```

Example output:

```text
Evaluation: 3/3 passed, 0 failed (100.0% pass rate)
[PASS] positive values
[PASS] negative and positive
[PASS] zero boundary
```

## Compare candidate implementations

Use `compare` to run multiple implementations against the same cases. This is useful when reviewing alternative solutions or comparing a reference implementation with a candidate implementation.

```python
from evaluator import TestCase, compare


def reference(a, b):
    return a + b


def candidate(a, b):
    return a - b


cases = [TestCase("2 + 3", args=(2, 3), expected=5)]
comparison = compare(
    {"reference": reference, "candidate": candidate},
    cases,
)
print(comparison.summary())
```

`ComparisonReport.winner` returns the candidate with the highest pass rate. If candidates tie, the first candidate in input order is returned. It is a pass-rate leader, not a claim that the implementation is universally correct or fastest.

## API overview

- `TestCase(name, args=(), kwargs=None, expected=None)`: describes one invocation and its expected return value.
- `evaluate(function, cases)`: returns an `EvaluationReport` for one callable.
- `compare(functions, cases)`: returns a `ComparisonReport` for named callables.
- `EvaluationReport`: exposes `total`, `passed`, `failed`, `success_rate`, `is_successful`, and `summary()`.
- `ComparisonReport`: exposes the ordered candidate reports, `winner`, and `summary()`.

An empty test suite has a 0% pass rate and is not considered successful. Equality is checked using Python's `==` operator.

## Running tests

```bash
python -m pip install pytest
python -m pytest -v
```

## Design and limitations

The evaluator is intentionally small and deterministic:

1. Validate the callable and test-case inputs.
2. Invoke the candidate once for each test case.
3. Compare the returned value with the expected value.
4. Capture ordinary exceptions as failed results and continue with the remaining cases.
5. Aggregate results into a report.

Current limitations:

- Candidate functions execute in the same Python process as the evaluator. **Only run trusted code.** This is not a security sandbox.
- There is no timeout, memory limit, or protection against infinite loops.
- The framework does not measure runtime performance or memory usage.
- It does not automatically generate edge cases, perform static analysis, or identify security vulnerabilities.
- A passing test suite is evidence only for the cases provided; it does not prove correctness for all possible inputs.

## Roadmap ideas

- Isolated subprocess execution with timeouts and resource limits.
- Optional property-based test generation.
- Benchmarking with repeatable timing methodology.
- Structured JSON report export.

## License

MIT
