"""Unit tests for the CarbonResult validator."""

import copy

from validator import validate_carbon_result


def _valid_result():
    """Return a valid CarbonResult dict."""
    return {
        "carbon_score": 50,
        "main_issues": [
            "Issue one",
            "Issue two",
            "Issue three",
        ],
        "estimated_co2": "~0.3g CO2 per 1000 calls",
        "quick_wins": [
            "Use caching",
            "Reduce iterations",
        ],
    }


class TestValidCarbonResult:
    """Tests that valid inputs return True."""

    def test_valid_result(self):
        assert validate_carbon_result(_valid_result()) is True

    def test_carbon_score_zero(self):
        result = _valid_result()
        result["carbon_score"] = 0
        assert validate_carbon_result(result) is True

    def test_carbon_score_hundred(self):
        result = _valid_result()
        result["carbon_score"] = 100
        assert validate_carbon_result(result) is True


class TestInvalidCarbonScore:
    """Tests for invalid carbon_score values."""

    def test_score_negative(self):
        result = _valid_result()
        result["carbon_score"] = -1
        assert validate_carbon_result(result) is False

    def test_score_above_100(self):
        result = _valid_result()
        result["carbon_score"] = 101
        assert validate_carbon_result(result) is False

    def test_score_float(self):
        result = _valid_result()
        result["carbon_score"] = 50.5
        assert validate_carbon_result(result) is False

    def test_score_string(self):
        result = _valid_result()
        result["carbon_score"] = "50"
        assert validate_carbon_result(result) is False

    def test_score_bool(self):
        result = _valid_result()
        result["carbon_score"] = True
        assert validate_carbon_result(result) is False

    def test_score_none(self):
        result = _valid_result()
        result["carbon_score"] = None
        assert validate_carbon_result(result) is False

    def test_score_missing(self):
        result = _valid_result()
        del result["carbon_score"]
        assert validate_carbon_result(result) is False


class TestInvalidMainIssues:
    """Tests for invalid main_issues values."""

    def test_too_few_issues(self):
        result = _valid_result()
        result["main_issues"] = ["Issue one", "Issue two"]
        assert validate_carbon_result(result) is False

    def test_too_many_issues(self):
        result = _valid_result()
        result["main_issues"] = ["A", "B", "C", "D"]
        assert validate_carbon_result(result) is False

    def test_empty_string_in_issues(self):
        result = _valid_result()
        result["main_issues"] = ["Issue one", "", "Issue three"]
        assert validate_carbon_result(result) is False

    def test_whitespace_only_string_in_issues(self):
        result = _valid_result()
        result["main_issues"] = ["Issue one", "   ", "Issue three"]
        assert validate_carbon_result(result) is False

    def test_non_string_in_issues(self):
        result = _valid_result()
        result["main_issues"] = ["Issue one", 42, "Issue three"]
        assert validate_carbon_result(result) is False

    def test_issues_not_a_list(self):
        result = _valid_result()
        result["main_issues"] = "not a list"
        assert validate_carbon_result(result) is False

    def test_issues_missing(self):
        result = _valid_result()
        del result["main_issues"]
        assert validate_carbon_result(result) is False


class TestInvalidEstimatedCo2:
    """Tests for invalid estimated_co2 values."""

    def test_empty_string(self):
        result = _valid_result()
        result["estimated_co2"] = ""
        assert validate_carbon_result(result) is False

    def test_whitespace_only(self):
        result = _valid_result()
        result["estimated_co2"] = "   \t\n"
        assert validate_carbon_result(result) is False

    def test_not_a_string(self):
        result = _valid_result()
        result["estimated_co2"] = 123
        assert validate_carbon_result(result) is False

    def test_missing(self):
        result = _valid_result()
        del result["estimated_co2"]
        assert validate_carbon_result(result) is False


class TestInvalidQuickWins:
    """Tests for invalid quick_wins values."""

    def test_too_few_wins(self):
        result = _valid_result()
        result["quick_wins"] = ["Only one"]
        assert validate_carbon_result(result) is False

    def test_too_many_wins(self):
        result = _valid_result()
        result["quick_wins"] = ["A", "B", "C"]
        assert validate_carbon_result(result) is False

    def test_empty_string_in_wins(self):
        result = _valid_result()
        result["quick_wins"] = ["Win one", ""]
        assert validate_carbon_result(result) is False

    def test_whitespace_only_in_wins(self):
        result = _valid_result()
        result["quick_wins"] = ["Win one", "  "]
        assert validate_carbon_result(result) is False

    def test_non_string_in_wins(self):
        result = _valid_result()
        result["quick_wins"] = ["Win one", 99]
        assert validate_carbon_result(result) is False

    def test_wins_not_a_list(self):
        result = _valid_result()
        result["quick_wins"] = "not a list"
        assert validate_carbon_result(result) is False

    def test_wins_missing(self):
        result = _valid_result()
        del result["quick_wins"]
        assert validate_carbon_result(result) is False


class TestNonDictInput:
    """Tests for non-dict inputs."""

    def test_none_input(self):
        assert validate_carbon_result(None) is False

    def test_list_input(self):
        assert validate_carbon_result([1, 2, 3]) is False

    def test_string_input(self):
        assert validate_carbon_result("hello") is False

    def test_int_input(self):
        assert validate_carbon_result(42) is False


class TestNoMutation:
    """Tests that the validator does not mutate the input."""

    def test_valid_input_not_mutated(self):
        result = _valid_result()
        original = copy.deepcopy(result)
        validate_carbon_result(result)
        assert result == original

    def test_invalid_input_not_mutated(self):
        result = {"carbon_score": 150, "main_issues": ["only one"]}
        original = copy.deepcopy(result)
        validate_carbon_result(result)
        assert result == original
