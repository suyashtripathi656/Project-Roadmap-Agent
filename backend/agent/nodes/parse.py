"""Parse and validate user input (title + description)."""

from agent.state import RoadmapState


def parse_input(state: RoadmapState) -> dict:
    """Validate and normalise the raw user input.

    Returns partial state updates:
    - Stripped title / description
    - Initialised control-flow fields (revision_count, needs_clarification …)

    Raises ValueError for invalid input so the API layer can return 422.
    """
    title = (state.get("project_title") or "").strip()
    description = (state.get("project_description") or "").strip()

    if len(title) < 3:
        raise ValueError("Project title must be at least 3 characters.")
    if len(title) > 200:
        raise ValueError("Project title must be at most 200 characters.")
    if len(description) < 10:
        raise ValueError("Project description must be at least 10 characters.")
    if len(description) > 2000:
        raise ValueError("Project description must be at most 2,000 characters.")

    return {
        "project_title": title,
        "project_description": description,
        "needs_clarification": False,
        "clarification_question": "",
        "revision_count": 0,
        "revision_needed": False,
        "revision_feedback": "",
        "research_results": [],
    }
