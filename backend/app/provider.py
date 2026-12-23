"""Pure mock policy. No database, file, network or execution handles."""

from typing import Protocol


class Provider(Protocol):
    def __call__(self, finding: str, history: list[list[dict]]) -> tuple[str, dict]: ...


def mock(finding: str, history: list[list[dict]]) -> tuple[str, dict]:
    if not history:
        return "get_finding", {"finding_id": finding}
    observation = history[0][0]["data"]
    package = observation["tool"] == "osv"
    if len(history) == 1:
        if package:
            return "get_dependency_metadata", {"package_id": finding}
        return "read_source", {
            "file_id": observation["file"],
            "start_line": 1,
            "end_line": 1,
        }
    if len(history) == 2:
        return "search_guidance", {
            "query": "dependency" if package else "marker",
            "limit": 1,
        }
    marker = (
        not package
        and observation["rule"] == "synthetic-marker"
        and history[1][0]["data"]["body"].strip()
        == "password = 'DUMMY_ONLY_NEVER_VALID'"
    )
    duplicate = observation["duplicate_of"] is not None
    disposition = (
        "duplicate"
        if duplicate
        else "likely_false_positive"
        if marker
        else "needs_review"
    )
    reason = (
        "The normalizer linked an earlier identical observation."
        if duplicate
        else "The source contains the exact synthetic dummy marker."
        if marker
        else "The observation alone cannot establish real impact."
    )
    return "submit_triage", {
        "result": {
            "finding_id": finding,
            "disposition": disposition,
            "priority": "informational" if marker else "medium",
            "evidence_ids": [item["id"] for batch in history for item in batch],
            "reason": reason,
            "recommendation": "Have a reviewer verify the observation and its context.",
            "uncertainty": "Synthetic input cannot establish deployment, reachability or exploitability.",
            "review_required": True,
        }
    }
