"""Web search wrapper using LangChain's free DuckDuckGoSearchRun."""

from __future__ import annotations

from typing import Any

from langchain_community.tools import DuckDuckGoSearchRun


def search_web(query: str) -> dict[str, Any]:
    """Run a single web search using DuckDuckGo (Free).

    Returns:
        {"summary": str, "citations": list[str]}
    """
    search = DuckDuckGoSearchRun()

    try:
        # DDG returns a concatenated string of snippets
        result = search.invoke(query)
        
        # We don't get structured citations easily from the basic run tool, 
        # so we just provide the snippets as the summary.
        return {
            "summary": result,
            "citations": ["DuckDuckGo Search"],
        }
    except Exception as e:
        return {
            "summary": f"Search failed: {e}",
            "citations": [],
        }
