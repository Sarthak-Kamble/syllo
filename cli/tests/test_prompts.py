from syllo_cli import prompts

NOTES = [
    {"created_at": "2026-12-01T10:00:00+00:00", "content": "first note"},
    {"created_at": "2026-12-02T10:00:00+00:00", "content": "second note"},
]


def test_prompt_contains_project_and_notes_oldest_first():
    project = {"name": "syllo", "description": "A journaling CLI"}
    system, user = prompts.build("post", project, NOTES)

    assert "Project: syllo" in user
    assert "A journaling CLI" in user
    assert user.index("first note") < user.index("second note")
    assert "ONLY facts" in system


def test_missing_description_is_marked():
    project = {"name": "syllo", "description": None}
    _, user = prompts.build("post", project, NOTES)

    assert "(not provided)" in user