"""Output node — converts the structured JSON roadmap into formatted markdown."""

from __future__ import annotations

from agent.state import RoadmapState


def format_output(state: RoadmapState) -> dict:
    """Convert the roadmap JSON dict into clean, readable markdown.

    The markdown is what the frontend renders in the result view.
    Each phase becomes a section with a task table, effort estimate,
    dependency chain, and key resources.
    """
    roadmap = state.get("roadmap", {})
    lines: list[str] = []

    # ── Header ───────────────────────────────────────────────────────
    title = roadmap.get("project_title", state.get("project_title", "Project"))
    project_type = roadmap.get("project_type", "").replace("_", " ").title()
    total_effort = roadmap.get("total_estimated_effort", "TBD")

    lines.append(f"# 🗺️ Roadmap: {title}")
    lines.append("")
    if project_type:
        lines.append(f"**Project Type:** {project_type}")
    lines.append(f"**Total Estimated Effort:** {total_effort}")
    lines.append("")

    # ── Tech stack summary ───────────────────────────────────────────
    tech = roadmap.get("tech_stack", {})
    if tech:
        lines.append("## 🛠️ Recommended Tech Stack")
        lines.append("")
        lines.append("| Category | Technology |")
        lines.append("|----------|------------|")
        for key, value in tech.items():
            if isinstance(value, list):
                value = ", ".join(value) if value else "—"
            label = key.replace("_", " ").title()
            lines.append(f"| {label} | {value or '—'} |")
        lines.append("")

    # ── Phases ───────────────────────────────────────────────────────
    phases = roadmap.get("phases", [])
    for phase in phases:
        num = phase.get("phase_number", "?")
        name = phase.get("phase_name", "Unnamed Phase")
        effort = phase.get("estimated_effort", "TBD")
        deps = phase.get("dependencies", [])

        lines.append(f"## Phase {num}: {name}")
        lines.append("")
        lines.append(f"⏱️ **Estimated Effort:** {effort}")

        if deps:
            dep_str = ", ".join(f"Phase {d}" for d in deps)
            lines.append(f"🔗 **Dependencies:** {dep_str}")
        lines.append("")

        # Task table
        tasks = phase.get("tasks", [])
        if tasks:
            lines.append("| # | Task | Description | Est. Hours |")
            lines.append("|---|------|-------------|------------|")
            for task in tasks:
                tid = task.get("task_id", "—")
                ttitle = task.get("title", "—")
                tdesc = task.get("description", "—")
                thours = task.get("estimated_hours", "—")
                lines.append(f"| {tid} | {ttitle} | {tdesc} | {thours} |")
            lines.append("")

        # Key resources
        resources = phase.get("key_resources", [])
        if resources:
            lines.append("**Key Resources:**")
            for r in resources:
                if r.startswith("http"):
                    lines.append(f"- [{r}]({r})")
                else:
                    lines.append(f"- {r}")
            lines.append("")

        lines.append("---")
        lines.append("")

    return {"formatted_output": "\n".join(lines)}
