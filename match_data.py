"""2026 FIFA World Cup — match data, team names, and bracket rules."""

from dataclasses import dataclass, field
from typing import Optional

# ---------------------------------------------------------------------------
# Match dataclass
# ---------------------------------------------------------------------------

@dataclass
class Match:
    match_id: int
    stage: str                          # "group", "R32", "R16", "QF", "SF", "3rd", "F"
    group: Optional[str]                # "A"-"L" for group stage, None for knockout
    date_str: str                       # UTC date "YYYY-MM-DD"
    utc_hour: int
    utc_min: int
    team1: str                          # canonical English name, or placeholder code
    team2: str
    venue: str
    score: Optional[str] = None         # e.g. "2-1", "1-1 (4-3 pen)"
    calendar_event_uid: Optional[str] = None

# ---------------------------------------------------------------------------
# Team name mapping (48 teams, English -> Chinese)
# ---------------------------------------------------------------------------

TEAM_CN: dict[str, str] = {
    "Mexico": "墨西哥", "South Africa": "南非", "South Korea": "韩国",
    "Czech Republic": "捷克", "Canada": "加拿大", "Bosnia and Herzegovina": "波黑",
    "Qatar": "卡塔尔", "Switzerland": "瑞士", "Brazil": "巴西",
    "Morocco": "摩洛哥", "Haiti": "海地", "Scotland": "苏格兰",
    "United States": "美国", "Paraguay": "巴拉圭", "Australia": "澳大利亚",
    "Turkey": "土耳其", "Germany": "德国", "Curaçao": "库拉索",
    "Ivory Coast": "科特迪瓦", "Ecuador": "厄瓜多尔", "Netherlands": "荷兰",
    "Japan": "日本", "Sweden": "瑞典", "Tunisia": "突尼斯",
    "Belgium": "比利时", "Egypt": "埃及", "Iran": "伊朗",
    "New Zealand": "新西兰", "Spain": "西班牙", "Cape Verde": "佛得角",
    "Saudi Arabia": "沙特", "Uruguay": "乌拉圭", "France": "法国",
    "Senegal": "塞内加尔", "Iraq": "伊拉克", "Norway": "挪威",
    "Argentina": "阿根廷", "Algeria": "阿尔及利亚", "Austria": "奥地利",
    "Jordan": "约旦", "Portugal": "葡萄牙", "DR Congo": "刚果(金)",
    "Uzbekistan": "乌兹别克", "Colombia": "哥伦比亚", "England": "英格兰",
    "Croatia": "克罗地亚", "Ghana": "加纳", "Panama": "巴拿马",
}

CN_TO_EN: dict[str, str] = {v: k for k, v in TEAM_CN.items()}

DEFAULT_HOT_TEAMS: set[str] = {
    "Argentina", "Brazil", "Portugal", "Netherlands", "Japan", "Morocco",
}

STAGE_CN: dict[str, str] = {
    "group": "小组赛",
    "R32": "32强赛",
    "R16": "16强赛",
    "QF": "1/4决赛",
    "SF": "半决赛",
    "3rd": "三四名决赛",
    "F": "决赛",
}

# ---------------------------------------------------------------------------
# Team name resolution
# ---------------------------------------------------------------------------

def resolve_team_name(name: str) -> Optional[str]:
    """Accept Chinese or English (case-insensitive), return canonical English name or None."""
    name = name.strip()
    if name in TEAM_CN:
        return name
    if name in CN_TO_EN:
        return CN_TO_EN[name]
    lower = name.lower()
    for en in TEAM_CN:
        if en.lower() == lower:
            return en
    return None


def get_all_team_names() -> list[tuple[str, str]]:
    """Return [(english, chinese), ...] sorted by English name."""
    return sorted(TEAM_CN.items(), key=lambda x: x[0])

# ---------------------------------------------------------------------------
# Group stage matches (72 matches, match_id 1-72)
# ---------------------------------------------------------------------------

_RAW_GROUP_MATCHES = [
    # Group A
    ("A", "2026-06-11", 19, 0, "Mexico", "South Africa", "Estadio Azteca, Mexico City"),
    ("A", "2026-06-12", 2, 0, "South Korea", "Czech Republic", "Estadio Akron, Zapopan"),
    ("A", "2026-06-18", 16, 0, "Czech Republic", "South Africa", "Mercedes-Benz Stadium, Atlanta"),
    ("A", "2026-06-19", 1, 0, "Mexico", "South Korea", "Estadio Akron, Zapopan"),
    ("A", "2026-06-25", 1, 0, "Czech Republic", "Mexico", "Estadio Azteca, Mexico City"),
    ("A", "2026-06-25", 1, 0, "South Africa", "South Korea", "Estadio BBVA, Guadalupe"),
    # Group B
    ("B", "2026-06-12", 19, 0, "Canada", "Bosnia and Herzegovina", "BMO Field, Toronto"),
    ("B", "2026-06-13", 19, 0, "Qatar", "Switzerland", "Levi's Stadium, Santa Clara"),
    ("B", "2026-06-18", 19, 0, "Switzerland", "Bosnia and Herzegovina", "SoFi Stadium, Inglewood"),
    ("B", "2026-06-18", 22, 0, "Canada", "Qatar", "BC Place, Vancouver"),
    ("B", "2026-06-24", 19, 0, "Switzerland", "Canada", "BC Place, Vancouver"),
    ("B", "2026-06-24", 19, 0, "Bosnia and Herzegovina", "Qatar", "Lumen Field, Seattle"),
    # Group C
    ("C", "2026-06-13", 22, 0, "Brazil", "Morocco", "MetLife Stadium, East Rutherford"),
    ("C", "2026-06-14", 1, 0, "Haiti", "Scotland", "Gillette Stadium, Foxborough"),
    ("C", "2026-06-19", 22, 0, "Scotland", "Morocco", "Gillette Stadium, Foxborough"),
    ("C", "2026-06-20", 0, 30, "Brazil", "Haiti", "Lincoln Financial Field, Philadelphia"),
    ("C", "2026-06-24", 22, 0, "Scotland", "Brazil", "Hard Rock Stadium, Miami Gardens"),
    ("C", "2026-06-24", 22, 0, "Morocco", "Haiti", "Mercedes-Benz Stadium, Atlanta"),
    # Group D
    ("D", "2026-06-13", 1, 0, "United States", "Paraguay", "SoFi Stadium, Inglewood"),
    ("D", "2026-06-14", 4, 0, "Australia", "Turkey", "BC Place, Vancouver"),
    ("D", "2026-06-19", 19, 0, "United States", "Australia", "Lumen Field, Seattle"),
    ("D", "2026-06-20", 3, 0, "Turkey", "Paraguay", "Levi's Stadium, Santa Clara"),
    ("D", "2026-06-26", 2, 0, "Turkey", "United States", "SoFi Stadium, Inglewood"),
    ("D", "2026-06-26", 2, 0, "Paraguay", "Australia", "Levi's Stadium, Santa Clara"),
    # Group E
    ("E", "2026-06-14", 17, 0, "Germany", "Curaçao", "NRG Stadium, Houston"),
    ("E", "2026-06-14", 23, 0, "Ivory Coast", "Ecuador", "Lincoln Financial Field, Philadelphia"),
    ("E", "2026-06-20", 20, 0, "Germany", "Ivory Coast", "BMO Field, Toronto"),
    ("E", "2026-06-21", 0, 0, "Ecuador", "Curaçao", "Arrowhead Stadium, Kansas City"),
    ("E", "2026-06-25", 20, 0, "Curaçao", "Ivory Coast", "Lincoln Financial Field, Philadelphia"),
    ("E", "2026-06-25", 20, 0, "Ecuador", "Germany", "MetLife Stadium, East Rutherford"),
    # Group F
    ("F", "2026-06-14", 20, 0, "Netherlands", "Japan", "AT&T Stadium, Arlington"),
    ("F", "2026-06-15", 2, 0, "Sweden", "Tunisia", "Estadio BBVA, Guadalupe"),
    ("F", "2026-06-20", 17, 0, "Netherlands", "Sweden", "NRG Stadium, Houston"),
    ("F", "2026-06-21", 4, 0, "Tunisia", "Japan", "Estadio BBVA, Guadalupe"),
    ("F", "2026-06-25", 23, 0, "Japan", "Sweden", "AT&T Stadium, Arlington"),
    ("F", "2026-06-25", 23, 0, "Tunisia", "Netherlands", "Arrowhead Stadium, Kansas City"),
    # Group G
    ("G", "2026-06-15", 19, 0, "Belgium", "Egypt", "Lumen Field, Seattle"),
    ("G", "2026-06-16", 1, 0, "Iran", "New Zealand", "SoFi Stadium, Inglewood"),
    ("G", "2026-06-21", 19, 0, "Belgium", "Iran", "SoFi Stadium, Inglewood"),
    ("G", "2026-06-22", 1, 0, "New Zealand", "Egypt", "BC Place, Vancouver"),
    ("G", "2026-06-27", 3, 0, "Egypt", "Iran", "Lumen Field, Seattle"),
    ("G", "2026-06-27", 3, 0, "New Zealand", "Belgium", "BC Place, Vancouver"),
    # Group H
    ("H", "2026-06-15", 16, 0, "Spain", "Cape Verde", "Mercedes-Benz Stadium, Atlanta"),
    ("H", "2026-06-15", 22, 0, "Saudi Arabia", "Uruguay", "Hard Rock Stadium, Miami Gardens"),
    ("H", "2026-06-21", 16, 0, "Spain", "Saudi Arabia", "Mercedes-Benz Stadium, Atlanta"),
    ("H", "2026-06-21", 22, 0, "Uruguay", "Cape Verde", "Hard Rock Stadium, Miami Gardens"),
    ("H", "2026-06-27", 0, 0, "Cape Verde", "Saudi Arabia", "NRG Stadium, Houston"),
    ("H", "2026-06-27", 0, 0, "Uruguay", "Spain", "Estadio Akron, Zapopan"),
    # Group I
    ("I", "2026-06-16", 19, 0, "France", "Senegal", "MetLife Stadium, East Rutherford"),
    ("I", "2026-06-16", 22, 0, "Iraq", "Norway", "Gillette Stadium, Foxborough"),
    ("I", "2026-06-22", 21, 0, "France", "Iraq", "Lincoln Financial Field, Philadelphia"),
    ("I", "2026-06-23", 0, 0, "Norway", "Senegal", "MetLife Stadium, East Rutherford"),
    ("I", "2026-06-26", 19, 0, "Norway", "France", "Gillette Stadium, Foxborough"),
    ("I", "2026-06-26", 19, 0, "Senegal", "Iraq", "BMO Field, Toronto"),
    # Group J
    ("J", "2026-06-17", 1, 0, "Argentina", "Algeria", "Arrowhead Stadium, Kansas City"),
    ("J", "2026-06-17", 4, 0, "Austria", "Jordan", "Levi's Stadium, Santa Clara"),
    ("J", "2026-06-22", 17, 0, "Argentina", "Austria", "AT&T Stadium, Arlington"),
    ("J", "2026-06-23", 3, 0, "Jordan", "Algeria", "Levi's Stadium, Santa Clara"),
    ("J", "2026-06-28", 2, 0, "Algeria", "Austria", "Arrowhead Stadium, Kansas City"),
    ("J", "2026-06-28", 2, 0, "Jordan", "Argentina", "AT&T Stadium, Arlington"),
    # Group K
    ("K", "2026-06-17", 17, 0, "Portugal", "DR Congo", "NRG Stadium, Houston"),
    ("K", "2026-06-18", 2, 0, "Uzbekistan", "Colombia", "Estadio Azteca, Mexico City"),
    ("K", "2026-06-23", 17, 0, "Portugal", "Uzbekistan", "NRG Stadium, Houston"),
    ("K", "2026-06-24", 2, 0, "Colombia", "DR Congo", "Estadio Akron, Zapopan"),
    ("K", "2026-06-27", 23, 30, "Colombia", "Portugal", "Hard Rock Stadium, Miami Gardens"),
    ("K", "2026-06-27", 23, 30, "DR Congo", "Uzbekistan", "Mercedes-Benz Stadium, Atlanta"),
    # Group L
    ("L", "2026-06-17", 20, 0, "England", "Croatia", "AT&T Stadium, Arlington"),
    ("L", "2026-06-17", 23, 0, "Ghana", "Panama", "BMO Field, Toronto"),
    ("L", "2026-06-23", 20, 0, "England", "Ghana", "Gillette Stadium, Foxborough"),
    ("L", "2026-06-23", 23, 0, "Panama", "Croatia", "BMO Field, Toronto"),
    ("L", "2026-06-27", 21, 0, "Panama", "England", "MetLife Stadium, East Rutherford"),
    ("L", "2026-06-27", 21, 0, "Croatia", "Ghana", "Lincoln Financial Field, Philadelphia"),
]

GROUP_MATCHES: list[Match] = [
    Match(
        match_id=i + 1, stage="group", group=row[0],
        date_str=row[1], utc_hour=row[2], utc_min=row[3],
        team1=row[4], team2=row[5], venue=row[6],
    )
    for i, row in enumerate(_RAW_GROUP_MATCHES)
]

# ---------------------------------------------------------------------------
# Knockout stage matches (32 matches, match_id 73-104)
# ---------------------------------------------------------------------------
# team1/team2 use position codes:
#   "1A" = Group A winner, "2C" = Group C runner-up
#   "3A/B/C/D/F" = best 3rd from one of groups A,B,C,D,F
#   "W73" = winner of match 73, "L101" = loser of match 101

_RAW_KNOCKOUT_MATCHES = [
    # ── Round of 32 (16 matches) ──
    ("R32", "2026-06-28", 19,  0, "2A",            "2B",            "SoFi Stadium, Inglewood"),            # 73
    ("R32", "2026-06-29", 17,  0, "1C",            "2F",            "NRG Stadium, Houston"),                # 74
    ("R32", "2026-06-29", 20, 30, "1E",            "3A/B/C/D/F",    "Gillette Stadium, Foxborough"),        # 75
    ("R32", "2026-06-30",  1,  0, "1F",            "2C",            "Estadio BBVA, Guadalupe"),             # 76
    ("R32", "2026-06-30", 17,  0, "2E",            "2I",            "AT&T Stadium, Arlington"),             # 77
    ("R32", "2026-06-30", 21,  0, "1I",            "3C/D/F/G/H",    "MetLife Stadium, East Rutherford"),    # 78
    ("R32", "2026-07-01",  1,  0, "1A",            "3C/E/F/H/I",    "Estadio Azteca, Mexico City"),         # 79
    ("R32", "2026-07-01", 16,  0, "1L",            "3E/H/I/J/K",    "Mercedes-Benz Stadium, Atlanta"),      # 80
    ("R32", "2026-07-01", 20,  0, "1G",            "3A/E/H/I/J",    "Lumen Field, Seattle"),                # 81
    ("R32", "2026-07-02",  0,  0, "1D",            "3B/E/F/I/J",    "Levi's Stadium, Santa Clara"),         # 82
    ("R32", "2026-07-02", 19,  0, "1H",            "2J",            "SoFi Stadium, Inglewood"),             # 83
    ("R32", "2026-07-02", 23,  0, "2K",            "2L",            "BMO Field, Toronto"),                  # 84
    ("R32", "2026-07-03",  3,  0, "1B",            "3E/F/G/I/J",    "BC Place, Vancouver"),                 # 85
    ("R32", "2026-07-03", 18,  0, "2D",            "2G",            "AT&T Stadium, Arlington"),             # 86
    ("R32", "2026-07-03", 22,  0, "1J",            "2H",            "Hard Rock Stadium, Miami Gardens"),    # 87
    ("R32", "2026-07-04",  1, 30, "1K",            "3D/E/I/J/L",    "Arrowhead Stadium, Kansas City"),      # 88
    # ── Round of 16 (8 matches) ──
    ("R16", "2026-07-04", 17,  0, "W73",           "W76",           "NRG Stadium, Houston"),                # 89
    ("R16", "2026-07-04", 21,  0, "W75",           "W78",           "Lincoln Financial Field, Philadelphia"), # 90
    ("R16", "2026-07-05", 20,  0, "W74",           "W77",           "MetLife Stadium, East Rutherford"),    # 91
    ("R16", "2026-07-06",  0,  0, "W79",           "W80",           "Estadio Azteca, Mexico City"),         # 92
    ("R16", "2026-07-06", 19,  0, "W84",           "W83",           "AT&T Stadium, Arlington"),             # 93
    ("R16", "2026-07-07",  0,  0, "W82",           "W81",           "Lumen Field, Seattle"),                # 94
    ("R16", "2026-07-07", 16,  0, "W87",           "W86",           "Mercedes-Benz Stadium, Atlanta"),      # 95
    ("R16", "2026-07-07", 20,  0, "W85",           "W88",           "BC Place, Vancouver"),                 # 96
    # ── Quarter-finals (4 matches) ──
    ("QF",  "2026-07-09", 20,  0, "W90",           "W89",           "Gillette Stadium, Foxborough"),        # 97
    ("QF",  "2026-07-10", 19,  0, "W93",           "W94",           "SoFi Stadium, Inglewood"),             # 98
    ("QF",  "2026-07-11", 21,  0, "W91",           "W92",           "Hard Rock Stadium, Miami Gardens"),    # 99
    ("QF",  "2026-07-12",  1,  0, "W95",           "W96",           "Arrowhead Stadium, Kansas City"),      # 100
    # ── Semi-finals (2 matches) ──
    ("SF",  "2026-07-14", 19,  0, "W97",           "W98",           "AT&T Stadium, Arlington"),             # 101
    ("SF",  "2026-07-15", 19,  0, "W99",           "W100",          "Mercedes-Benz Stadium, Atlanta"),      # 102
    # ── Third-place match ──
    ("3rd", "2026-07-18", 21,  0, "L101",          "L102",          "Hard Rock Stadium, Miami Gardens"),    # 103
    # ── Final ──
    ("F",   "2026-07-19", 19,  0, "W101",          "W102",          "MetLife Stadium, East Rutherford"),    # 104
]

KNOCKOUT_MATCHES: list[Match] = [
    Match(
        match_id=73 + i, stage=row[0], group=None,
        date_str=row[1], utc_hour=row[2], utc_min=row[3],
        team1=row[4], team2=row[5], venue=row[6],
    )
    for i, row in enumerate(_RAW_KNOCKOUT_MATCHES)
]

ALL_MATCHES: list[Match] = GROUP_MATCHES + KNOCKOUT_MATCHES

# ---------------------------------------------------------------------------
# Third-place team candidate pools for R32 matches
# ---------------------------------------------------------------------------
# Maps R32 match_id → frozenset of groups whose 3rd-place team could fill that slot.

THIRD_PLACE_POOLS: dict[int, frozenset[str]] = {
    75: frozenset("ABCDF"),
    78: frozenset("CDFGH"),
    79: frozenset("CEFHI"),
    80: frozenset("EHIJK"),
    81: frozenset("AEHIJ"),
    82: frozenset("BEFIJ"),
    85: frozenset("EFGIJ"),
    88: frozenset("DEIJL"),
}

def resolve_third_place_assignment(
    qualifying_groups: frozenset[str],
) -> Optional[dict[int, str]]:
    """Given the 8 groups whose 3rd-place teams qualify, return a mapping
    {R32_match_id: group_letter} assigning each 3rd-place team to a match.
    Returns None if no valid assignment exists.
    Uses backtracking to find a valid bipartite matching.
    """
    if len(qualifying_groups) != 8:
        return None

    match_ids = sorted(THIRD_PLACE_POOLS.keys())
    remaining = set(qualifying_groups)
    assignment: dict[int, str] = {}

    def _backtrack(idx: int) -> bool:
        if idx == len(match_ids):
            return len(remaining) == 0
        mid = match_ids[idx]
        pool = THIRD_PLACE_POOLS[mid]
        for g in sorted(pool & remaining):
            assignment[mid] = g
            remaining.discard(g)
            if _backtrack(idx + 1):
                return True
            remaining.add(g)
            del assignment[mid]
        return False

    if _backtrack(0):
        return dict(assignment)
    return None

# ---------------------------------------------------------------------------
# Placeholder display helpers
# ---------------------------------------------------------------------------

def placeholder_to_cn(code: str) -> str:
    """Convert a position code to a Chinese display string.
    Examples:
        "1A" → "A组第1"
        "2C" → "C组第2"
        "3A/B/C/D/F" → "最佳第3(A/B/C/D/F)"
        "W73" → "M73胜者"
        "L101" → "M101负者"
    """
    if code.startswith("W"):
        mid = code[1:]
        return f"M{mid}胜者"
    if code.startswith("L"):
        mid = code[1:]
        return f"M{mid}负者"
    if code.startswith("3"):
        groups = code[1:]
        return f"最佳第3({groups})"
    if code.startswith("1") and len(code) == 2:
        return f"{code[1]}组第1"
    if code.startswith("2") and len(code) == 2:
        return f"{code[1]}组第2"
    return code


def _get_match(match_id: int) -> Optional[Match]:
    for m in ALL_MATCHES:
        if m.match_id == match_id:
            return m
    return None


def match_title_cn(match: Match, include_score: bool = True) -> str:
    """Generate a Chinese display title for a match.
    Group stage:  "⚽ 墨西哥 vs 南非"          (pre-match)
                  "⚽ 墨西哥 1-2 南非"          (post-match with score)
    Knockout:     "⚽ 32强赛: A组第1 vs C/E/F/H/I组第3"  (before teams known)
                  "⚽ 32强赛: 法国 vs 德国"               (teams resolved)
                  "⚽ 法国 2-1 德国"                      (post-match)
    """
    t1 = TEAM_CN.get(match.team1, placeholder_to_cn(match.team1))
    t2 = TEAM_CN.get(match.team2, placeholder_to_cn(match.team2))

    if include_score and match.score:
        return f"⚽ {t1} {match.score} {t2}"

    stage_prefix = ""
    if match.stage != "group":
        stage_prefix = f"{STAGE_CN.get(match.stage, match.stage)}: "

    return f"⚽ {stage_prefix}{t1} vs {t2}"
