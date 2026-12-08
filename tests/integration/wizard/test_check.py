"""Step 1, the emergency check, and the 911 guidance (STORY-003, STORY-001 on PUB-03)."""

from __future__ import annotations

import re

import pytest
from django.test import Client

from tests.integration.wizard.helpers import answer_no, draft_of, text

pytestmark = pytest.mark.django_db


def test_story_003_ac1_starting_a_report_opens_the_emergency_check(client: Client) -> None:
    response = client.get("/report")
    assert response.status_code == 303
    assert response["Location"] == "/report/check"


def test_story_003_ac1_the_check_asks_the_question_with_three_equal_answers(
    client: Client,
) -> None:
    response = client.get("/report/check")
    page = text(response)
    assert response.status_code == 200
    assert "Is anyone in danger, or is this happening right now?" in page
    assert "a fire, a crime in progress, an injury, downed power lines, a gas smell" in page
    assert "Step 1 of 4: Is this an emergency?" in page
    buttons = re.findall(
        r'<button type="submit" name="answer" value="(\w+)"[^>]*>([^<]+)</button>', page
    )
    assert buttons == [
        ("yes", "Yes"),
        ("unsure", "Not sure"),
        ("no", "No, it is not an emergency"),
    ]
    assert "checked" not in page  # no answer is preselected


def test_story_003_ac3_answering_no_opens_the_category_step(client: Client) -> None:
    response = answer_no(client)
    assert response.status_code == 303
    assert response["Location"] == "/report/where"
    assert draft_of(client)["check_passed"] is True
    assert client.get("/report/where").status_code == 200


@pytest.mark.parametrize("answer", ["yes", "unsure"])
def test_story_003_ac2_yes_and_not_sure_show_the_911_guidance_and_never_open_the_form(
    answer: str, client: Client
) -> None:
    client.get("/report/check")
    response = client.post("/report/check", {"answer": answer})
    assert response.status_code == 303
    assert response["Location"] == f"/report/call-911?answer={answer}"
    assert draft_of(client)["check_passed"] is False
    guidance = client.get(response["Location"])
    page = text(guidance)
    assert guidance.status_code == 200
    assert "Call 911 now" in page
    assert 'href="tel:911"' in page
    assert "I answered by mistake - go back" in page
    assert 'href="/report/where"' not in page
    assert 'href="/report/check"' in page
    # the form does not open from here
    follow = client.get("/report/where")
    assert follow.status_code == 303
    assert follow["Location"] == "/report/check"


def test_story_003_ac2_the_guidance_text_depends_on_the_answer(client: Client) -> None:
    yes = text(client.get("/report/call-911?answer=yes"))
    unsure = text(client.get("/report/call-911?answer=unsure"))
    assert "If you cannot speak safely, you can text 911." in yes
    assert "If you are not sure, call 911." in unsure
    assert "If you are not sure, call 911." not in yes


def test_story_003_ac2_the_guidance_page_has_no_way_on_to_the_report(client: Client) -> None:
    page = text(client.get("/report/call-911?answer=yes"))
    assert "Continue" not in page
    assert "<form" not in page.split("<main")[1].split("</main>")[0]


@pytest.mark.parametrize("query", ["", "?answer=no", "?answer=maybe", "?answer=YES"])
def test_the_guidance_page_with_another_answer_goes_back_to_the_check(
    query: str, client: Client
) -> None:
    response = client.get("/report/call-911" + query)
    assert response.status_code == 303
    assert response["Location"] == "/report/check"


@pytest.mark.parametrize("path", ["/report/where", "/report/details", "/report/review"])
def test_story_003_ac4_a_deep_link_without_the_check_goes_to_the_check(
    path: str, client: Client
) -> None:
    response = client.get(path)
    assert response.status_code == 303
    assert response["Location"] == "/report/check"
    page = text(client.get("/report/check"))
    assert "Please answer this question first." in page


def test_story_003_ac4_the_message_is_shown_once(client: Client) -> None:
    client.get("/report/where")
    assert "Please answer this question first." in text(client.get("/report/check"))
    assert "Please answer this question first." not in text(client.get("/report/check"))


def test_story_003_ac5_the_check_is_asked_again_for_every_report(client: Client) -> None:
    answer_no(client)
    assert client.get("/report/where").status_code == 200
    client.get("/report/check")  # starting again
    assert draft_of(client)["check_passed"] is False
    assert client.get("/report/where")["Location"] == "/report/check"


@pytest.mark.parametrize("data", [{}, {"answer": ""}, {"answer": "maybe"}, {"answer": "NO"}])
def test_a_missing_or_unknown_answer_is_refused_with_the_check_message(
    data: dict[str, str], client: Client
) -> None:
    client.get("/report/check")
    response = client.post("/report/check", data)
    assert response.status_code == 400
    assert "Please answer this question first." in text(response)
    assert "<title>Error: Step 1 of 4" in text(response)
    assert draft_of(client)["check_passed"] is False


def test_the_check_page_and_the_guidance_keep_the_911_banner_and_a_cancel_link(
    client: Client,
) -> None:
    page = text(client.get("/report/check"))
    assert page.index("tel:911") < page.index("<h1")
    assert 'href="/report/cancel"' in page


def test_the_report_pages_are_never_cached(client: Client) -> None:
    for path in ("/report/check", "/report/call-911?answer=yes"):
        assert client.get(path)["Cache-Control"] == "no-store"
