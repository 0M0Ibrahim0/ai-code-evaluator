import pytest

from evaluator import TestCase, compare, evaluate


def test_all_cases_pass():
    report = evaluate(
        lambda a, b: a + b,
        [
            TestCase("positive", args=(2, 3), expected=5),
            TestCase("negative", args=(-2, 1), expected=-1),
        ],
    )
    assert report.is_successful
    assert report.total == 2
    assert report.passed == 2
    assert report.failed == 0
    assert report.success_rate == 1.0


def test_mismatch_is_reported_and_evaluation_continues():
    report = evaluate(
        lambda value: value * 2,
        [
            TestCase("correct", args=(2,), expected=4),
            TestCase("wrong expectation", args=(3,), expected=5),
            TestCase("later case", args=(4,), expected=8),
        ],
    )
    assert report.passed == 2
    assert report.failed == 1
    assert report.results[1].actual == 6
    assert report.results[1].error is None


def test_exception_is_captured():
    def explode():
        raise ValueError("invalid input")

    report = evaluate(explode, [TestCase("exception case", expected=10)])
    assert report.failed == 1
    assert report.results[0].error == "ValueError: invalid input"


def test_keyword_arguments_are_supported():
    def greet(*, name):
        return f"hello {name}"

    report = evaluate(
        greet,
        [TestCase("keyword argument", kwargs={"name": "Ada"}, expected="hello Ada")],
    )
    assert report.is_successful


def test_empty_cases_are_not_reported_as_success():
    report = evaluate(lambda: None, [])
    assert report.total == 0
    assert report.passed == 0
    assert report.failed == 0
    assert report.success_rate == 0.0
    assert not report.is_successful


def test_summary_contains_counts_and_failure_name():
    report = evaluate(lambda x: x, [TestCase("identity", args=(1,), expected=2)])
    summary = report.summary()
    assert "0/1 passed" in summary
    assert "[FAIL] identity" in summary


def test_none_is_a_valid_expected_value():
    report = evaluate(lambda: None, [TestCase("none result", expected=None)])
    assert report.is_successful


def test_cases_can_be_a_generator():
    cases = (TestCase(f"case-{value}", args=(value,), expected=value * 2) for value in range(3))
    report = evaluate(lambda value: value * 2, cases)
    assert report.passed == 3


def test_invalid_function_is_rejected():
    with pytest.raises(TypeError, match="callable"):
        evaluate(42, [])


def test_invalid_case_item_is_rejected():
    with pytest.raises(TypeError, match=r"cases\[0\]"):
        evaluate(lambda: None, ["not a test case"])


def test_test_case_requires_non_empty_name():
    with pytest.raises(ValueError, match="non-empty string"):
        TestCase("   ")


def test_test_case_requires_tuple_args():
    with pytest.raises(TypeError, match="args must be a tuple"):
        TestCase("bad args", args=[1, 2])


def test_kwargs_are_copied_on_creation():
    kwargs = {"name": "Ada"}
    case = TestCase("copy kwargs", kwargs=kwargs, expected="Ada")
    kwargs["name"] = "Grace"
    assert case.kwargs == {"name": "Ada"}


def test_comparison_evaluates_multiple_candidates():
    report = compare(
        {
            "addition": lambda a, b: a + b,
            "subtraction": lambda a, b: a - b,
        },
        [TestCase("two plus three", args=(2, 3), expected=5)],
    )
    assert report.candidates[0].report.is_successful
    assert report.candidates[1].report.failed == 1
    assert report.winner == "addition"
    assert "Top candidate by pass rate: addition" in report.summary()


def test_comparison_reuses_generator_cases_for_every_candidate():
    cases = (TestCase(f"case-{n}", args=(n,), expected=n) for n in range(2))
    report = compare({"first": lambda n: n, "second": lambda n: n + 1}, cases)
    assert report.candidates[0].report.passed == 2
    assert report.candidates[1].report.failed == 2


def test_comparison_requires_at_least_one_candidate():
    with pytest.raises(ValueError, match="at least one candidate"):
        compare({}, [])


def test_comparison_rejects_non_callable_candidate():
    with pytest.raises(TypeError, match="must be callable"):
        compare({"broken": 123}, [])
