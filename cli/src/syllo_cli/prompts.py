from datetime import datetime

POST_SYSTEM = """\
You write LinkedIn posts for a software engineer who builds in public.
Write in first person, plainly, the way an engineer talks to peers.

Rules:
- Use ONLY facts found in the notes. Never invent numbers, tools, results or feelings.
- If a detail is missing, leave it out. Do not guess reasons or outcomes.
- Open with a specific moment, problem or decision. No generic opening line.
- 150 to 250 words, in short paragraphs of one or two sentences.
- No emojis. At most two hashtags, on the last line.
- Avoid buzzwords such as "excited to share" and "game-changer".
- End with one concrete lesson, or an honest open question.
- Output only the post text, nothing else.
"""

SYSTEM_PROMPTS = {"post": POST_SYSTEM}
KINDS = tuple(SYSTEM_PROMPTS)


def _day(iso_utc: str) -> str:
    return datetime.fromisoformat(iso_utc).astimezone().strftime("%Y-%m-%d")


def build(kind: str, project: dict, notes: list[dict]) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for a draft."""
    lines = [
        f"Project: {project['name']}",
        f"Why I'm building it: {project['description'] or '(not provided)'}",
        "",
        "Notes, oldest first:",
    ]
    for n in notes:
        lines.append(f"- {_day(n['created_at'])}: {n['content']}")
    lines += ["", "Write the post."]
    return SYSTEM_PROMPTS[kind], "\n".join(lines)