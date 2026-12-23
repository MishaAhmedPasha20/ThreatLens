"""Strict inputs and review-only suggestions for the mock investigator."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

Key = Annotated[str, Field(pattern="^[0-9a-f]{32}$")]
Text = Annotated[str, Field(min_length=1, max_length=512)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class FindingArgs(Strict):
    finding_id: Key


class SourceArgs(Strict):
    file_id: Key
    start_line: int = Field(ge=1, le=1)
    end_line: int = Field(ge=1, le=1)


class GuidanceArgs(Strict):
    query: str = Field(min_length=1, max_length=80, pattern=r"^[\w][\w .-]*$")
    limit: int = Field(ge=1, le=3)


class PackageArgs(Strict):
    package_id: Key


class Suggestion(Strict):
    finding_id: Key
    disposition: Literal[
        "supported", "likely_false_positive", "duplicate", "needs_review"
    ]
    priority: Literal["critical", "high", "medium", "low", "informational"]
    evidence_ids: list[Key] = Field(min_length=1, max_length=8)
    reason: Text
    recommendation: Text
    uncertainty: Text
    review_required: StrictBool

    @field_validator("review_required")
    @classmethod
    def mandatory(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Review is mandatory")
        return value


class Submission(Strict):
    result: Suggestion


TOOLS = {
    "get_finding": FindingArgs,
    "read_source": SourceArgs,
    "search_guidance": GuidanceArgs,
    "get_dependency_metadata": PackageArgs,
    "submit_triage": Submission,
}
