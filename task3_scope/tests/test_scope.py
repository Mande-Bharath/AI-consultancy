from pathlib import Path

from fastapi.testclient import TestClient

from src.agents import clean_and_extract, estimate, review
from src.chunker import chunk_transcript
from src.main import app
from src.models import ProductFit, Requirement, Scope, ScopeTask
from src.store import ScopeStore, diff_scopes


def test_chunker_keeps_speaker_timestamp_and_overlap():
    transcript = """00:00 Client: Need a domain.
00:10 Consultant: Do you need billing?
00:20 Client: Yes, add billing.
00:30 Consultant: Keep it mobile-friendly."""
    chunks = chunk_transcript(transcript, chunk_size=2, overlap=1)

    assert len(chunks) >= 2
    assert chunks[0].quotes[0].speaker == "Client"
    assert chunks[0].quotes[0].timestamp == "00:00"
    assert chunks[-1].quotes


def test_requirement_and_estimate_pipeline():
    chunk = chunk_transcript("00:00 Client: Add members, billing, and custom domains.")[0]
    requirements = clean_and_extract([chunk])
    fits = [
        ProductFit(requirement_id=item.id, existing_setting="Platform setting", custom_code_needed=False)
        for item in requirements
    ]
    tasks, assumptions, risks = estimate(requirements, fits)

    assert requirements
    assert tasks
    assert assumptions
    assert risks
    assert not review(tasks)


def test_scope_diff_add_remove_and_out_of_scope():
    old = Scope(
        client="Acme", requirements=[Requirement(id="REQ-1", summary="Custom domain", quotes=[])],
        product_fits=[], tasks=[ScopeTask(id="TASK-1", name="Implement domain", hours=8)],
        assumptions=[], risks=[], proposal="old",
    )
    new = Scope(
        client="Acme", requirements=[Requirement(id="REQ-2", summary="Mobile app", quotes=[])],
        product_fits=[], tasks=[ScopeTask(id="TASK-2", name="Implement mobile app", hours=4)],
        assumptions=[], risks=[], proposal="new",
    )

    diff = diff_scopes(old, new)

    assert diff.added == ["TASK-2"]
    assert diff.removed == ["TASK-1"]
    assert diff.out_of_scope == []


def test_excluded_requirements_are_not_estimated_and_are_flagged():
    transcript = """00:00 Client: Keep member accounts.
00:10 Client: Remove custom domain setup from the launch scope.
00:20 Client: Email notifications will be out of scope until a later quote."""
    requirements = clean_and_extract(chunk_transcript(transcript))
    fits = [
        ProductFit(requirement_id=item.id, existing_setting="Platform setting", custom_code_needed=False)
        for item in requirements
    ]
    tasks, _, _ = estimate(requirements, fits)

    assert "Custom domain setup" in [item.summary for item in requirements if item.scope_status == "out_of_scope"]
    assert "Email notifications" in [item.summary for item in requirements if item.scope_status == "out_of_scope"]
    assert all("domain" not in task.name.lower() and "email" not in task.name.lower() for task in tasks)


def test_approval_gate(tmp_path):
    store = ScopeStore(str(tmp_path / "scope.sqlite"))
    scope = Scope(client="Acme", requirements=[], product_fits=[], tasks=[], assumptions=[], risks=[], proposal="draft")
    _, metadata = store.save("acme", scope)

    assert store.get_latest("acme") is not None
    assert store.approve("acme", int(metadata["version"]), "Reviewer")["status"] == "ready_for_client"
    assert store.get_version("acme", int(metadata["version"])) is not None


def test_second_meeting_diff_marks_removed_and_out_of_scope_work():
    first_requirements = clean_and_extract(
        chunk_transcript(
            "00:00 Client: Need members, billing, custom domains, and email notifications."
        )
    )
    first_fits = [
        ProductFit(requirement_id=item.id, existing_setting="Setting", custom_code_needed=False)
        for item in first_requirements
    ]
    first_tasks, assumptions, risks = estimate(first_requirements, first_fits)
    first = Scope(
        client="Acme",
        requirements=first_requirements,
        product_fits=first_fits,
        tasks=first_tasks,
        assumptions=assumptions,
        risks=risks,
        proposal="First proposal",
    )

    follow_up_requirements = clean_and_extract(
        chunk_transcript(
            """00:00 Client: Keep member accounts and billing.
00:20 Client: Remove custom domain setup from the launch scope.
00:40 Client: Email notifications will be out of scope until a later quote."""
        )
    )
    follow_up_fits = [
        ProductFit(requirement_id=item.id, existing_setting="Setting", custom_code_needed=False)
        for item in follow_up_requirements
    ]
    follow_up_tasks, assumptions, risks = estimate(follow_up_requirements, follow_up_fits)
    follow_up = Scope(
        client="Acme",
        requirements=follow_up_requirements,
        product_fits=follow_up_fits,
        tasks=follow_up_tasks,
        assumptions=assumptions,
        risks=risks,
        proposal="Updated proposal",
    )

    diff = diff_scopes(first, follow_up)

    assert "TASK-002" in diff.removed
    assert "TASK-006" in diff.removed
    assert "Custom domain setup" in diff.out_of_scope
    assert "Email notifications" in diff.out_of_scope


def test_three_transcripts_exist():
    folder = Path(__file__).parents[1] / "data" / "transcripts"
    assert len(list(folder.glob("*.txt"))) == 3


def test_health_and_ui():
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert "Meeting-to-Scope Agent" in client.get("/ui").text
