"""Small, offline evaluator for this lab's synthetic detection fixtures.

It intentionally supports only the exact-match subset used by the checked-in
EventBridge patterns. It does not claim to emulate the AWS service.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PATTERN_DIRECTORY = PROJECT_ROOT / "detections" / "event-patterns"
FIXTURE_DIRECTORY = PROJECT_ROOT / "evidence" / "synthetic"

DETECTION_IDS = {
    "root-account-activity": "AWS-CT-001",
    "cloudtrail-configuration-change": "AWS-CT-002",
    "access-key-created": "AWS-CT-003",
    "privileged-policy-attached": "AWS-CT-004",
}


def load_json(path: Path) -> Any:
    """Load UTF-8 JSON from a repository path."""
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def eventbridge_subset_matches(pattern: Any, event: Any) -> bool:
    """Evaluate nested objects and arrays of permitted exact values."""
    if isinstance(pattern, dict):
        if not isinstance(event, dict):
            return False
        return all(
            key in event and eventbridge_subset_matches(value, event[key])
            for key, value in pattern.items()
        )

    if isinstance(pattern, list):
        return event in pattern

    return pattern == event


def evaluate_eventbridge_fixture(pattern_name: str, fixture_name: str) -> bool:
    pattern = load_json(PATTERN_DIRECTORY / f"{pattern_name}.json")
    event = load_json(FIXTURE_DIRECTORY / f"{fixture_name}.json")
    return eventbridge_subset_matches(pattern, event)


def count_sandbox_denials(
    events: list[dict[str, Any]], role_name: str, threshold: int = 3
) -> tuple[int, bool]:
    """Return total matching denials and whether any UTC five-minute period qualifies.

    Use the fixture's event time as an offline proxy for metric time. Periods
    include their start and exclude their end, independent of input order.
    """
    if type(threshold) is not int or threshold < 1:
        raise ValueError("threshold must be a positive integer")
    periods: Counter[datetime] = Counter()
    for event in events:
        error_code = str(event.get("errorCode", ""))
        issuer = (
            event.get("userIdentity", {})
            .get("sessionContext", {})
            .get("sessionIssuer", {})
            .get("userName")
        )
        if issuer == role_name and (
            "AccessDenied" in error_code or error_code == "UnauthorizedOperation"
        ):
            stamp = event.get("eventTime")
            if not isinstance(stamp, str):
                raise ValueError("matching denial needs eventTime")
            instant = datetime.fromisoformat(stamp.removesuffix("Z") + ("+00:00" if stamp.endswith("Z") else ""))
            if instant.tzinfo is None:
                raise ValueError("eventTime needs a timezone")
            utc = instant.astimezone(timezone.utc)
            bucket = utc.replace(minute=utc.minute - utc.minute % 5, second=0, microsecond=0)
            periods[bucket] += 1
    return sum(periods.values()), max(periods.values(), default=0) >= threshold


def expected_fixture_results() -> dict[str, bool]:
    """Return the expected positive match for each discrete detection."""
    results = {
        detection_id: evaluate_eventbridge_fixture(name, name)
        for name, detection_id in DETECTION_IDS.items()
    }
    denied_events = load_json(FIXTURE_DIRECTORY / "access-denied-sequence.json")
    _, results["AWS-CT-005"] = count_sandbox_denials(
        denied_events, "aws-detection-lab-sandbox"
    )
    return results

