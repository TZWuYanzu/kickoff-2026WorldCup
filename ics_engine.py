"""Generate standard iCalendar (.ics) files for cross-platform calendar import."""

import os
from typing import Optional

ICS_DIR = os.path.dirname(os.path.abspath(__file__))
ICS_FILE = os.path.join(ICS_DIR, "worldcup2026.ics")


def _ics_datetime(date_str: str, hour: int, minute: int) -> str:
    """Convert to iCalendar UTC datetime format: 20260612T190000Z"""
    y, m, d = date_str.split("-")
    return f"{y}{m}{d}T{hour:02d}{minute:02d}00Z"


def _ics_escape(text: str) -> str:
    """Escape special characters for iCalendar text fields."""
    return text.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def generate_ics(
    matches: list[dict],
    output_path: Optional[str] = None,
) -> str:
    """Generate a .ics file from match data.

    Each match dict should have:
        match_id, title, date_str (UTC), utc_hour, utc_min,
        venue, notes, duration_hours (default 2)

    Returns the output file path.
    """
    path = output_path or ICS_FILE

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//worldcup-calendar//2026 FIFA World Cup//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:2026 FIFA 世界杯",
    ]

    for m in matches:
        mid = m["match_id"]
        uid = f"worldcup2026-M{mid}@worldcup-calendar"
        dtstart = _ics_datetime(m["date_str"], m["utc_hour"], m["utc_min"])

        end_hour = m["utc_hour"] + m.get("duration_hours", 2)
        end_date = m["date_str"]
        if end_hour >= 24:
            end_hour -= 24
            from datetime import datetime, timedelta
            y, mo, d = m["date_str"].split("-")
            dt = datetime(int(y), int(mo), int(d)) + timedelta(days=1)
            end_date = f"{dt.year}-{dt.month:02d}-{dt.day:02d}"
        dtend = _ics_datetime(end_date, end_hour, m["utc_min"])

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTART:{dtstart}",
            f"DTEND:{dtend}",
            f"SUMMARY:{_ics_escape(m['title'])}",
            f"LOCATION:{_ics_escape(m.get('venue', ''))}",
            f"DESCRIPTION:{_ics_escape(m.get('notes', ''))}",
            "STATUS:CONFIRMED",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\r\n".join(lines) + "\r\n")

    return path
