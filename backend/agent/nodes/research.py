"""Research node — uses DuckDuckGo web search to find current best practices."""

from __future__ import annotations

import datetime

from agent.state import RoadmapState
from tools.web_search import search_web


def research(state: RoadmapState) -> dict:
    """Run 2 targeted web searches based on the classified project type.

    Searches:
    1. Best frameworks/libraries for this project type (current year)
    2. Deployment & CI/CD best practices for this project type

    Results are appended to research_results via the operator.add reducer.
    """
    project_type = state.get("project_type", "software project")
    tech_hints = state.get("project_metadata", {}).get("tech_stack_hints", [])
    year = datetime.date.today().year

    # Make the project type human-readable for search queries
    type_label = project_type.replace("_", " ")

    # Build search queries
    queries = [
        (
            f"Best frameworks libraries and tools for building a {type_label} "
            f"in {year}"
            + (f" using {', '.join(tech_hints[:3])}" if tech_hints else "")
        ),
        (
            f"Deployment CI/CD testing best practices for {type_label} "
            f"projects {year}"
        ),
    ]

    results: list[str] = []

    for query in queries:
        try:
            search_result = search_web(query)
            summary = search_result.get("summary", "")
            citations = search_result.get("citations", [])

            formatted = f"## Research: {query}\n\n{summary}"
            if citations:
                formatted += "\n\n**Sources:**\n" + "\n".join(
                    f"- {url}" for url in citations[:5]
                )
            results.append(formatted)
        except Exception as e:
            # Don't fail the whole pipeline if a search fails
            results.append(
                f"## Research: {query}\n\n"
                f"_Search unavailable: {e!s}_"
            )

    return {"research_results": results}
