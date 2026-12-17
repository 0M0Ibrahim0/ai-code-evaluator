from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TestCase:
    """One function invocation and its expected result."""

    __test__ = False  # Prevent pytest from treating this data model as a test class.

    name: str
    args: tuple[Any, ...] = ()
    kwargs: Mapping[str, Any] | None = None
    expected: Any = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("TestCase.name must be a non-empty string")
        if not isinstance(self.args, tuple):
            raise TypeError("TestCase.args must be a tuple")
        if self.kwargs is not None and not isinstance(self.kwargs, Mapping):
            raise TypeError("TestCase.kwargs must be a mapping or None")
        # Copy kwargs so later mutations to the caller's dictionary do not
        # unexpectedly change this test case.
        object.__setattr__(self, "kwargs", dict(self.kwargs or {}))


@dataclass(frozen=True)
class TestResult:
    name: str
    passed: bool
    expected: Any
    actual: Any = None
    error: str | None = None


@dataclass(frozen=True)
class EvaluationReport:
    results: tuple[TestResult, ...]

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return sum(result.passed for result in self.results)

    @property
    def failed(self) -> int:
        return self.total - self.passed

    @property
    def success_rate(self) -> float:
        if not self.results:
            return 0.0
        return self.passed / self.total

    @property
    def is_successful(self) -> bool:
        return bool(self.results) and self.failed == 0

    def summary(self) -> str:
        percentage = self.success_rate * 100
        lines = [
            f"Evaluation: {self.passed}/{self.total} passed, {self.failed} failed "
            f"({percentage:.1f}% pass rate)"
        ]
        for result in self.results:
            status = "PASS" if result.passed else "FAIL"
            if result.error:
                detail = f" — {result.error}"
            elif not result.passed:
                detail = f" — expected {result.expected!r}, got {result.actual!r}"
            else:
                detail = ""
            lines.append(f"[{status}] {result.name}{detail}")
        return "\n".join(lines)


@dataclass(frozen=True)
class CandidateEvaluation:
    name: str
    report: EvaluationReport


@dataclass(frozen=True)
class ComparisonReport:
    """Evaluation reports for multiple implementations of the same task."""

    candidates: tuple[CandidateEvaluation, ...]

    @property
    def winner(self) -> str | None:
        """Return the highest-scoring candidate; ties keep input order."""
        if not self.candidates:
            return None
        best = max(self.candidates, key=lambda item: item.report.success_rate)
        return best.name

    def summary(self) -> str:
        lines = ["Candidate comparison:"]
        for candidate in self.candidates:
            report = candidate.report
            lines.append(
                f"- {candidate.name}: {report.passed}/{report.total} passed "
                f"({report.success_rate * 100:.1f}%)"
            )
        if self.winner is not None:
            lines.append(f"Top candidate by pass rate: {self.winner}")
        return "\n".join(lines)


def _validate_cases(cases: Iterable[TestCase]) -> tuple[TestCase, ...]:
    if isinstance(cases, (str, bytes)):
        raise TypeError("cases must be an iterable of TestCase objects")
    try:
        materialized = tuple(cases)
    except TypeError as exc:
        raise TypeError("cases must be an iterable of TestCase objects") from exc
    for index, case in enumerate(materialized):
        if not isinstance(case, TestCase):
            raise TypeError(f"cases[{index}] must be a TestCase, got {type(case).__name__}")
    return materialized


def evaluate(
    function: Callable[..., Any],
    cases: Iterable[TestCase],
) -> EvaluationReport:
    """Evaluate a trusted callable against test cases, capturing per-case exceptions.

    Candidate code runs in-process. Do not pass untrusted code to this function.
    """
    if not callable(function):
        raise TypeError("function must be callable")

    validated_cases = _validate_cases(cases)
    results: list[TestResult] = []
    for case in validated_cases:
        try:
            actual = function(*case.args, **case.kwargs)
        except Exception as exc:  # Record the failure and continue with later cases.
            results.append(
                TestResult(
                    name=case.name,
                    passed=False,
                    expected=case.expected,
                    error=f"{type(exc).__name__}: {exc}",
                )
            )
        else:
            results.append(
                TestResult(
                    name=case.name,
                    passed=(actual == case.expected),
                    expected=case.expected,
                    actual=actual,
                )
            )
    return EvaluationReport(results=tuple(results))


def compare(
    functions: Mapping[str, Callable[..., Any]],
    cases: Iterable[TestCase],
) -> ComparisonReport:
    """Compare named implementations against the same reusable test cases."""
    if not isinstance(functions, Mapping):
        raise TypeError("functions must be a mapping of candidate names to callables")
    if not functions:
        raise ValueError("functions must contain at least one candidate")

    validated_cases = _validate_cases(cases)
    candidates: list[CandidateEvaluation] = []
    for name, function in functions.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("candidate names must be non-empty strings")
        if not callable(function):
            raise TypeError(f"candidate {name!r} must be callable")
        candidates.append(CandidateEvaluation(name, evaluate(function, validated_cases)))
    return ComparisonReport(tuple(candidates))
