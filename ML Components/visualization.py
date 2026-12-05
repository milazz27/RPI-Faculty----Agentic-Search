"""Convert ranked faculty rows into a Plotly scene and node details."""

import json
import re
from ast import literal_eval
from html import escape
from math import cos, pi, sin, sqrt, tau
from textwrap import shorten
from urllib.parse import urlsplit

import pandas as pd
import plotly.graph_objects as go


MAP_RADIUS = 100
DEPARTMENT_COLORS = (
    "#6ee0ca", "#8fb9ff", "#f6a8cd", "#b7d88b", "#ffb380", "#c8adff",
    "#72d5f5", "#ff939d", "#ebd784", "#e2b7a5", "#9bb0d4", "#a6d6b9",
)


def faculty_positions(similarities, radius=MAP_RADIUS):
    """Spread directions on a sphere, then scale by the exact similarity radius."""
    count = len(similarities)
    golden_angle = pi * (3 - sqrt(5))
    positions = []
    for index, score in enumerate(similarities):
        distance = radius * (1 - min(score, 1.0))
        vertical = 1 - 2 * (index + 0.5) / count
        horizontal = sqrt(1 - vertical**2)
        angle = index * golden_angle
        positions.append((
            distance * horizontal * cos(angle),
            distance * horizontal * sin(angle),
            distance * vertical,
        ))
    return positions


def faculty_details(row):
    def text(column):
        value = row.get(column)
        return " ".join(str(value).split()) if pd.notna(value) else ""

    def list_text(column):
        value = row.get(column)
        if isinstance(value, str) and value.startswith("["):
            try:
                value = literal_eval(value)
            except (SyntaxError, ValueError):
                return text(column)
        if isinstance(value, (list, tuple)):
            return ", ".join(str(item).strip() for item in value if str(item).strip())
        return text(column)

    def phone(column):
        value = text(column)
        digits = "".join(character for character in value if character.isdigit())
        if len(digits) == 10:
            return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
        return value

    profile_url = text("faculty_profile_url") or text("faculty_directory_page_url")
    parsed = urlsplit(profile_url)
    email = text("email")
    return {
        "id": profile_url,
        "profile_url": profile_url if parsed.scheme in ("http", "https") and parsed.netloc else "",
        "name": f"{text('first_name')} {text('last_name')}".strip() or "Faculty profile",
        "title": text("title"),
        "department": text("core_department") or text("primary_department") or "Department unavailable",
        "similarity": float(row["similarity"]),
        "primary_focus": text("primary_research_focus_areas").removeprefix("Primary Research Focus").strip(),
        "other_focus": text("other_focus_areas").removeprefix("Other Focus Areas").strip(),
        "research_areas": list_text("research_areas"),
        "research_centers": list_text("research_centers"),
        "summary": shorten(text("research_summary"), width=1200, placeholder="…"),
        "bio": shorten(re.sub(r"^Bio(?=[A-Z])", "", text("bio")), width=1500, placeholder="…"),
        "email": email if "@" in email and " " not in email else "",
        "phone": phone("phone_number"),
        "office": text("office"),
    }


def build_visualization(query, matches):
    """Build the scene from ranked results without changing the search scores."""
    faculty = [faculty_details(row) for _, row in matches.iterrows()]
    if not faculty:
        return {"query": query, "figure": None, "faculty": []}

    departments = sorted({member["department"] for member in faculty})
    colors = {
        department: DEPARTMENT_COLORS[index % len(DEPARTMENT_COLORS)]
        for index, department in enumerate(departments)
    }
    for member in faculty:
        member["color"] = colors[member["department"]]

    positions = faculty_positions([member["similarity"] for member in faculty])
    for member, position in zip(faculty, positions):
        member["position"] = [round(value, 3) for value in position]
    x, y, z = zip(*positions)
    planets = go.Scatter3d(
        x=x, y=y, z=z, mode="markers", meta="faculty",
        customdata=[
            [member["id"], escape(member["name"]), escape(member["department"]), member["similarity"]]
            for member in faculty
        ],
        marker=dict(size=[7] * len(faculty), color=[member["color"] for member in faculty],
                    line=dict(color="#121b30", width=1)),
        hovertemplate="<b>%{customdata[1]}</b><br>%{customdata[2]}<extra></extra>",
    )
    sun = go.Scatter3d(
        x=[0], y=[0], z=[0], mode="markers", text=[escape(query)],
        marker=dict(size=15, color="#ffd678", line=dict(color="#fff0c7", width=2)),
        hovertemplate="<b>Search query</b><br>%{text}<extra></extra>",
    )
    figure = go.Figure([planets, sun])

    # Reference rings make distance easier to read without adding axes or labels.
    angles = [tau * step / 96 for step in range(97)]
    for fraction in (0.25, 0.5, 0.75, 1):
        ring = MAP_RADIUS * fraction
        figure.add_scatter3d(
            x=[ring * cos(angle) for angle in angles], y=[ring * sin(angle) for angle in angles],
            z=[0] * len(angles), mode="lines", line=dict(color="#303b55", width=2), hoverinfo="skip",
        )

    axis = dict(visible=False, range=[-105, 105])
    figure.update_layout(
        template=None, showlegend=False, margin=dict(l=0, r=0, b=0, t=0),
        paper_bgcolor="#11182b", font=dict(color="#fff", family="Inter, sans-serif"),
        hoverlabel=dict(bgcolor="#fdfcf9", font=dict(color="#1f1d1a", size=14)),
        scene=dict(
            bgcolor="#11182b", aspectmode="cube", dragmode="orbit",
            xaxis=axis, yaxis=axis, zaxis=axis,
            camera=dict(eye=dict(x=1.5, y=1.45, z=0.95)),
        ),
    )
    return {"query": query, "figure": json.loads(figure.to_json()), "faculty": faculty}