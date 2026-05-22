"""Validation module for CarbonResult dictionaries."""


def validate_carbon_result(result: dict) -> bool:
    """Validate that a dict conforms to the CarbonResult schema.

    Checks that:
    - result is a dictionary
    - carbon_score is an integer in [0, 100]
    - main_issues is a list of exactly 3 non-empty strings
    - estimated_co2 is a non-empty string
    - quick_wins is a list of exactly 2 non-empty strings

    Returns True if all constraints are met, False otherwise.
    Does not mutate the input.

    Args:
        result: A dictionary to validate against the CarbonResult schema.

    Returns:
        True if valid, False otherwise.
    """
    if not isinstance(result, dict):
        return False

    # Validate carbon_score: must be int in [0, 100]
    carbon_score = result.get("carbon_score")
    if not isinstance(carbon_score, int) or isinstance(carbon_score, bool):
        return False
    if carbon_score < 0 or carbon_score > 100:
        return False

    # Validate main_issues: must be list of exactly 3 non-empty strings
    main_issues = result.get("main_issues")
    if not isinstance(main_issues, list):
        return False
    if len(main_issues) != 3:
        return False
    for issue in main_issues:
        if not isinstance(issue, str) or not issue.strip():
            return False

    # Validate estimated_co2: must be a non-empty string
    estimated_co2 = result.get("estimated_co2")
    if not isinstance(estimated_co2, str) or not estimated_co2.strip():
        return False

    # Validate quick_wins: must be list of exactly 2 non-empty strings
    quick_wins = result.get("quick_wins")
    if not isinstance(quick_wins, list):
        return False
    if len(quick_wins) != 2:
        return False
    for win in quick_wins:
        if not isinstance(win, str) or not win.strip():
            return False

    return True
