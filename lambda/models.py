"""Data models for CarbonLens analysis results."""

import json
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class CarbonResult:
    """Structured result of a carbon footprint analysis.

    Fields:
        carbon_score: Integer 0-100 where 100 = most energy-intensive.
        main_issues: Exactly 3 strings describing inefficiencies.
        estimated_co2: Human-readable CO2 estimate string.
        quick_wins: Exactly 2 actionable recommendations.
    """

    carbon_score: int
    main_issues: list
    estimated_co2: str
    quick_wins: list

    def to_json(self) -> str:
        """Serialize to a valid JSON string containing all four fields.

        Returns:
            A JSON string with carbon_score, main_issues, estimated_co2,
            and quick_wins fields.
        """
        return json.dumps({
            "carbon_score": self.carbon_score,
            "main_issues": self.main_issues,
            "estimated_co2": self.estimated_co2,
            "quick_wins": self.quick_wins,
        })

    @classmethod
    def from_json(cls, raw: str) -> "CarbonResult":
        """Parse a JSON string and return a CarbonResult instance.

        Args:
            raw: A JSON string containing all four CarbonResult fields.

        Returns:
            A CarbonResult object with matching field values.

        Raises:
            ValueError: If the string is not valid JSON or is missing
                required fields.
        """
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, TypeError) as e:
            raise ValueError(f"Invalid JSON: {e}") from e

        required_fields = ("carbon_score", "main_issues", "estimated_co2", "quick_wins")
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")

        return cls(
            carbon_score=data["carbon_score"],
            main_issues=data["main_issues"],
            estimated_co2=data["estimated_co2"],
            quick_wins=data["quick_wins"],
        )


@dataclass
class ErrorResult:
    """Structured error result written to S3 when analysis fails.

    Fields:
        error: Always True, indicates this is an error response.
        message: Human-readable error description (max 256 characters).
        timestamp: ISO 8601 formatted timestamp with UTC timezone.
    """

    error: bool = True
    message: str = ""
    timestamp: str = ""

    def __post_init__(self):
        """Set timestamp to current UTC time in ISO 8601 format if not provided."""
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_json(self) -> str:
        """Serialize to a valid JSON string with error, message, and timestamp fields.

        The timestamp is in ISO 8601 format with UTC timezone.

        Returns:
            A JSON string containing error (bool), message (str),
            and timestamp (str in ISO 8601 format).
        """
        return json.dumps({
            "error": self.error,
            "message": self.message,
            "timestamp": self.timestamp,
        })
