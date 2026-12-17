"""Validate Block Kit element ``fallback`` against real-shape Slack payloads.

The upstream java-slack-sdk samples only ship ``fallback`` as plain text, but
real ``conversations.history`` / ``conversations.replies`` responses put a
``rich_text_section`` object there on app-unfurl blocks under
``messages[].attachments[].blocks[].elements[]`` — which used to abort the whole
replies page with a ValidationError and wedge channel backfill on every retry.

The fixtures live under ``tests/fixtures/`` rather than ``samples/``: the
widening is owned by the hardening pass in ``scripts/build.py``, which covers
every generated module rather than the two a genson sample can reach.
"""

import json
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

from slack_types.web_api.conversations_history_response import (
    ConversationsHistoryResponse,
)
from slack_types.web_api.conversations_replies_response import (
    ConversationsRepliesResponse,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"

CASES: list[tuple[str, type[BaseModel]]] = [
    ("web-api/conversations.history/rich_text_fallback.json", ConversationsHistoryResponse),
    ("web-api/conversations.replies/rich_text_fallback.json", ConversationsRepliesResponse),
]


def _load(fixture: str) -> dict:
    return json.loads((FIXTURES / fixture).read_text())


@pytest.mark.parametrize(("fixture", "model"), CASES)
def test_rich_text_section_fallback_validates(fixture: str, model: type[BaseModel]) -> None:
    parsed = model.model_validate(_load(fixture))
    elements = parsed.messages[0].attachments[0].blocks[0].elements

    assert elements[1].fallback == {
        "type": "rich_text_section",
        "elements": [{"type": "text", "text": "Open", "style": {"bold": True}}],
    }
    # The plain-text form the samples captured must still parse as a string.
    assert elements[2].fallback == "16x16px image"


@pytest.mark.parametrize(("fixture", "model"), CASES)
def test_attachment_fallback_stays_text(fixture: str, model: type[BaseModel]) -> None:
    payload = _load(fixture)
    payload["messages"][0]["attachments"][0]["fallback"] = {"type": "rich_text_section"}
    with pytest.raises(ValidationError):
        model.model_validate(payload)


@pytest.mark.parametrize(("fixture", "model"), CASES)
def test_element_fallback_still_rejects_garbage(fixture: str, model: type[BaseModel]) -> None:
    payload = _load(fixture)
    payload["messages"][0]["attachments"][0]["blocks"][0]["elements"][1]["fallback"] = [1]
    with pytest.raises(ValidationError):
        model.model_validate(payload)
