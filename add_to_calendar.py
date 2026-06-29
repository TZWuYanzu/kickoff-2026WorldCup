#!/usr/bin/env python3
"""2026 World Cup calendar manager — CLI entry point.

Usage:
    python3 add_to_calendar.py init   [--my-teams T1 T2 ...] [--dry-run]
    python3 add_to_calendar.py update [--results-json FILE]
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from typing import Optional

from match_data import (
    TEAM_CN, CN_TO_EN, DEFAULT_HOT_TEAMS, STAGE_CN,
    GROUP_MATCHES, KNOCKOUT_MATCHES, ALL_MATCHES,
    MATCH_BY_ID, NEXT_ROUNDS,
    THIRD_PLACE_POOLS,
    Match, resolve_team_name, get_all_team_names,
    match_title_cn, placeholder_to_cn,
    resolve_third_place_assignment,
)
import calendar_engine as cal
import ics_engine

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calendar_state.json")

CAL_RED    = ("世界杯-我的主队",  (65535, 0, 0))
CAL_YELLOW = ("世界杯-热门场次", (65535, 50000, 0))
CAL_GREEN  = ("世界杯-一般场次", (0, 45000, 0))
CAL_BLUE   = ("世界杯-淘汰赛",  (0, 20000, 65535))

COLOR_ICON = {"red": "🔴", "yellow": "🟡", "green": "🟢", "blue": "🔵"}

# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------

def get_local_time(
    utc_hour: int, utc_min: int, date_str: str, tz_offset: int = 8
) -> tuple[str, int, int]:
    """Convert UTC to local time. Returns (local_date_str, local_hour, local_min)."""
    from datetime import datetime, timedelta
    y, mo, d = date_str.split("-")
    dt = datetime(int(y), int(mo), int(d), utc_hour, utc_min)
    dt += timedelta(hours=tz_offset)
    return f"{dt.year}-{dt.month:02d}-{dt.day:02d}", dt.hour, dt.minute


def fmt_time(hour: int, minute: int) -> str:
    return f"{hour:02d}:{minute:02d}"

# ---------------------------------------------------------------------------
# Color classification
# ---------------------------------------------------------------------------

def classify_match(
    match: Match, my_teams: set[str], hot_teams: set[str], tz_offset: int,
) -> str:
    """Classify a match color. For knockout with unresolved placeholders, returns 'blue'."""
    t1_is_real = match.team1 in TEAM_CN
    t2_is_real = match.team2 in TEAM_CN

    if my_teams and ((t1_is_real and match.team1 in my_teams) or
                     (t2_is_real and match.team2 in my_teams)):
        return "red"
    if (t1_is_real and match.team1 in hot_teams) or \
       (t2_is_real and match.team2 in hot_teams):
        _, local_h, local_m = get_local_time(
            match.utc_hour, match.utc_min, match.date_str, tz_offset
        )
        if local_h * 60 + local_m >= 7 * 60:
            return "yellow_candidate"

    if match.stage != "group":
        return "blue"
    return "green"


def _yellow_priority(match: Match, local_h: int, local_m: int) -> int:
    score = 0
    tier_a = {"Argentina", "Portugal", "Brazil"}
    tier_b = {"Netherlands", "Japan", "Morocco"}
    for team in (match.team1, match.team2):
        if team in tier_a:
            score += 25
        elif team in tier_b:
            score += 15
    if match.team1 in DEFAULT_HOT_TEAMS and match.team2 in DEFAULT_HOT_TEAMS:
        score += 20
    if 8 <= local_h <= 11:
        score += 10
    elif 7 <= local_h < 8 or 11 < local_h <= 12:
        score += 5
    return score


def compute_colors(
    matches: list[Match], my_teams: set[str], hot_teams: set[str],
    tz_offset: int = 8, yellow_max_per_day: int = 3,
) -> list[str]:
    raw = []
    yellow_candidates = []

    for i, m in enumerate(matches):
        c = classify_match(m, my_teams, hot_teams, tz_offset)
        local_date, local_h, local_m = get_local_time(
            m.utc_hour, m.utc_min, m.date_str, tz_offset
        )
        raw.append(c)
        if c == "yellow_candidate":
            pri = _yellow_priority(m, local_h, local_m)
            yellow_candidates.append((i, local_date, pri))

    yellow_candidates.sort(key=lambda x: x[2], reverse=True)
    day_counts: dict[str, int] = defaultdict(int)
    yellow_set: set[int] = set()
    for idx, ld, _ in yellow_candidates:
        if day_counts[ld] < yellow_max_per_day:
            yellow_set.add(idx)
            day_counts[ld] += 1

    return [
        "red" if c == "red"
        else ("yellow" if i in yellow_set else "green") if c == "yellow_candidate"
        else "green"
        for i, c in enumerate(raw)
    ]

# ---------------------------------------------------------------------------
# State persistence
# ---------------------------------------------------------------------------

def save_state(state: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def load_state() -> Optional[dict]:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

# ---------------------------------------------------------------------------
# Team name resolution helper
# ---------------------------------------------------------------------------

def resolve_team_list(raw_names: list[str]) -> list[str]:
    resolved = []
    errors = []
    for name in raw_names:
        en = resolve_team_name(name)
        if en is None:
            errors.append(name)
        else:
            resolved.append(en)
    if errors:
        print(f"ERROR: unrecognized team name(s): {', '.join(errors)}")
        print("Available teams:")
        for en, cn in get_all_team_names():
            print(f"  {cn} / {en}")
        sys.exit(1)
    return resolved

# ---------------------------------------------------------------------------
# Knockout color classification (for resolved teams)
# ---------------------------------------------------------------------------

def _classify_knockout(
    team1: str, team2: str, my_teams: set[str], hot_teams: set[str],
    default: str = "blue",
) -> str:
    """Classify knockout match color based on resolved team names."""
    t1_real = team1 in TEAM_CN
    t2_real = team2 in TEAM_CN
    if my_teams and ((t1_real and team1 in my_teams) or
                     (t2_real and team2 in my_teams)):
        return "red"
    if (t1_real and team1 in hot_teams) or (t2_real and team2 in hot_teams):
        return "yellow"
    return default

# ---------------------------------------------------------------------------
# Calendar name for a given match + color
# ---------------------------------------------------------------------------

def _resolve_account(args: argparse.Namespace) -> str:
    """Determine which calendar account to use.
    Priority: --account flag > auto-detect (iCloud > first available).
    """
    if getattr(args, "account", None):
        return args.account

    account = cal.detect_default_account()
    if account is None:
        print("ERROR: 未检测到日历账户")
        print("请确保 Calendar.app 已配置至少一个账户")
        sys.exit(1)

    accounts = cal.list_calendar_accounts()
    if len(accounts) > 1:
        print(f"  检测到 {len(accounts)} 个日历账户，自动选择: {account}")
        print(f"  如需更改，请使用 --account 参数指定")
        print(f"  可用账户: {', '.join(a['name'] for a in accounts)}")
        print()

    return account


def _try_resolve_account(args: argparse.Namespace) -> Optional[str]:
    """Non-fatal account detection. Returns None if detection fails."""
    if getattr(args, "account", None):
        return args.account
    return cal.detect_default_account()


def cal_name_for(color: str) -> str:
    mapping = {
        "red": CAL_RED[0],
        "yellow": CAL_YELLOW[0],
        "green": CAL_GREEN[0],
        "blue": CAL_BLUE[0],
    }
    return mapping[color]

# ---------------------------------------------------------------------------
# Action: init
# ---------------------------------------------------------------------------

def run_init(args: argparse.Namespace) -> None:
    my_teams: set[str] = set()
    if args.my_teams:
        my_teams = set(resolve_team_list(args.my_teams))

    hot_teams = DEFAULT_HOT_TEAMS - my_teams
    tz_offset = args.timezone

    # Load existing state for incremental mode
    existing_state = load_state()
    existing_events = existing_state.get("events", {}) if existing_state else {}

    # Compute colors for group matches
    group_colors = compute_colors(GROUP_MATCHES, my_teams, hot_teams, tz_offset, args.yellow_max)

    has_red = any(c == "red" for c in group_colors)
    has_yellow = any(c == "yellow" for c in group_colors)

    is_incremental = len(existing_events) > 0
    mode_label = "增量补充" if is_incremental else "全量写入"

    print("=" * 60)
    print(f"2026 FIFA 世界杯 — {mode_label}赛程至 macOS 日历")
    print("=" * 60)
    print()
    if my_teams:
        cn_names = ", ".join(TEAM_CN.get(t, t) for t in sorted(my_teams))
        print(f"  🔴 我的主队: {cn_names}")
    hot_cn = ", ".join(TEAM_CN.get(t, t) for t in sorted(hot_teams))
    print(f"  🟡 热门球队: {hot_cn}")
    print(f"  🟢 其余小组赛")
    print(f"  🔵 淘汰赛 (32强→决赛)")
    print(f"  🌏 时区: UTC+{tz_offset} | 黄色每天上限: {args.yellow_max}")
    if is_incremental:
        print(f"  📋 已有 {len(existing_events)} 场事件，仅补充缺失")
    print()

    if args.dry_run:
        print("  [DRY RUN] 仅预览，不写入日历\n")

    # Ensure calendars exist (create only if missing, never delete)
    if not args.dry_run and not args.ics:
        account = _resolve_account(args)
        cals_needed = []
        if has_red:
            cals_needed.append(CAL_RED)
        if has_yellow:
            cals_needed.append(CAL_YELLOW)
        cals_needed.append(CAL_GREEN)
        cals_needed.append(CAL_BLUE)
        created_count = 0
        for name, rgb in cals_needed:
            if not cal.calendar_exists(name):
                if cal.create_calendar(name, rgb, account):
                    created_count += 1
                else:
                    print(f"ERROR: failed to create calendar '{name}'")
                    sys.exit(1)
        if created_count > 0:
            print(f"  新建 {created_count} 个日历 (账户: {account})\n")
        elif not is_incremental:
            print(f"  日历已就绪\n")

    # Preserve existing state, merge in new events
    state = existing_state or {
        "my_teams": sorted(my_teams),
        "hot_teams": sorted(hot_teams),
        "timezone_offset": tz_offset,
        "events": {},
        "scores": {},
        "standings": {},
    }
    state["my_teams"] = sorted(my_teams)
    state["hot_teams"] = sorted(hot_teams)
    state["timezone_offset"] = tz_offset

    counts = {"created": 0, "skipped": 0}

    # ── Group stage ──
    print("── 小组赛 (72场) ──\n")
    for i, m in enumerate(GROUP_MATCHES):
        color = group_colors[i]
        _write_match_incremental(
            m, color, state, tz_offset, args.dry_run, counts,
            total_label=f"{m.match_id:02d}/104",
        )

    # ── Knockout stage ──
    print("\n── 淘汰赛 (32场) ──\n")
    for m in KNOCKOUT_MATCHES:
        _write_match_incremental(
            m, "blue", state, tz_offset, args.dry_run, counts,
            total_label=f"{m.match_id}/104",
        )

    if not args.dry_run:
        save_state(state)

    # Export .ics if requested
    if args.ics:
        _export_ics(state, tz_offset)

    print()
    print("=" * 60)
    mode = "[DRY RUN] " if args.dry_run else ""
    print(f"  {mode}完成! 新增 {counts['created']} 场, 已存在 {counts['skipped']} 场")
    print("=" * 60)


def _export_ics(state: dict, tz_offset: int) -> None:
    """Build and export .ics file from current state."""
    ics_matches = []
    for m in ALL_MATCHES:
        mid_str = str(m.match_id)
        ev = state.get("events", {}).get(mid_str, {})

        t1 = ev.get("team1", m.team1)
        t2 = ev.get("team2", m.team2)
        score = ev.get("score")
        t1_cn = TEAM_CN.get(t1, placeholder_to_cn(t1))
        t2_cn = TEAM_CN.get(t2, placeholder_to_cn(t2))

        if score:
            title = f"⚽ {t1_cn} {score} {t2_cn}"
        elif m.stage != "group":
            stage_cn = STAGE_CN.get(m.stage, m.stage)
            title = f"⚽ {stage_cn}: {t1_cn} vs {t2_cn}"
        else:
            title = f"⚽ {t1_cn} vs {t2_cn}"

        local_date, local_h, local_m = get_local_time(
            m.utc_hour, m.utc_min, m.date_str, tz_offset
        )
        stage_label = f"{m.group}组" if m.stage == "group" else STAGE_CN.get(m.stage, m.stage)
        notes = f"{stage_label} | 北京时间 {fmt_time(local_h, local_m)} | {m.venue}"

        ics_matches.append({
            "match_id": m.match_id,
            "title": title,
            "date_str": m.date_str,
            "utc_hour": m.utc_hour,
            "utc_min": m.utc_min,
            "venue": m.venue,
            "notes": notes,
        })

    path = ics_engine.generate_ics(ics_matches)
    print(f"\n  📄 已导出: {path}")
    print("  双击文件或发送到手机即可导入日历")


def _write_match_incremental(
    m: Match, color: str, state: dict, tz_offset: int,
    dry_run: bool, counts: dict, total_label: str,
) -> None:
    mid_str = str(m.match_id)
    existing = state["events"].get(mid_str)

    local_date, local_h, local_m = get_local_time(
        m.utc_hour, m.utc_min, m.date_str, tz_offset
    )
    time_str = fmt_time(local_h, local_m)

    if m.stage == "group":
        stage_label = f"{m.group}组"
    else:
        stage_label = STAGE_CN.get(m.stage, m.stage)

    t1_cn = TEAM_CN.get(m.team1, placeholder_to_cn(m.team1))
    t2_cn = TEAM_CN.get(m.team2, placeholder_to_cn(m.team2))

    # Skip if event already exists in calendar
    if existing and existing.get("uid"):
        icon = "⏭️"
        print(
            f"{icon} [{total_label}] {stage_label}: "
            f"{t1_cn} vs {t2_cn} | 已存在"
        )
        counts["skipped"] += 1
        return

    icon = COLOR_ICON[color]
    target_cal = cal_name_for(color)
    title = match_title_cn(m, include_score=False)
    notes = f"{stage_label} | 北京时间 {time_str} | {m.venue}"

    print(
        f"{icon} [{total_label}] {stage_label}: "
        f"{t1_cn} vs {t2_cn} | 北京 {local_date} {time_str}"
    )

    if not dry_run:
        year, month, _ = local_date.split("-")
        day = int(local_date.split("-")[2])
        end_h = local_h + 2
        end_day = day
        if end_h >= 24:
            end_h -= 24
            end_day += 1

        uid = cal.add_event(
            calendar_name=target_cal,
            title=title,
            start=(int(year), int(month), day, local_h, local_m),
            end=(int(year), int(month), end_day, end_h, local_m),
            location=m.venue,
            notes=notes,
        )
        if uid:
            counts["created"] += 1
            state["events"][mid_str] = {
                "match_id": m.match_id,
                "stage": m.stage,
                "calendar_name": target_cal,
                "color": color,
                "uid": uid,
                "team1": m.team1,
                "team2": m.team2,
                "score": None,
            }
    else:
        counts["created"] += 1

# ---------------------------------------------------------------------------
# Action: update
# ---------------------------------------------------------------------------

def run_update(args: argparse.Namespace) -> None:
    state = load_state()
    if not state:
        print("ERROR: 未找到 calendar_state.json，请先运行 init")
        sys.exit(1)

    tz_offset = state.get("timezone_offset", 8)
    results: dict[str, dict] = {}

    # Load results from JSON file (produced by skill or manual)
    if args.results_json:
        with open(args.results_json, "r", encoding="utf-8") as f:
            results = json.load(f)
    else:
        # Try default path
        default_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "latest_results.json"
        )
        if os.path.exists(default_path):
            with open(default_path, "r", encoding="utf-8") as f:
                results = json.load(f)
        else:
            print("ERROR: 未找到比赛结果文件")
            print("请通过 Skill 自动获取结果，或提供 --results-json 参数")
            print("结果文件格式: {\"match_id\": {\"score\": \"2-1\", \"team1\": \"...\", \"team2\": \"...\"}}")
            sys.exit(1)

    print("=" * 60)
    print("2026 FIFA 世界杯 — 更新比赛结果")
    print("=" * 60)
    print()

    updated_scores = 0
    updated_brackets = 0

    # Step 1: Update scores for completed matches
    print("── 更新比分 ──\n")
    for mid_str, result_data in sorted(results.items(), key=lambda x: int(x[0])):
        mid = int(mid_str)
        score = result_data.get("score")
        if not score:
            continue

        event_info = state["events"].get(mid_str)
        if not event_info:
            print(f"  ⚠️  M{mid}: 日历中无此事件，跳过")
            continue

        old_score = event_info.get("score")
        if old_score == score:
            continue

        # Update match data in state
        event_info["score"] = score
        if "team1" in result_data:
            event_info["team1"] = result_data["team1"]
        if "team2" in result_data:
            event_info["team2"] = result_data["team2"]
        state["scores"][mid_str] = score

        # Build new title
        t1 = event_info.get("team1", "")
        t2 = event_info.get("team2", "")
        t1_cn = TEAM_CN.get(t1, t1)
        t2_cn = TEAM_CN.get(t2, t2)
        new_title = f"⚽ {t1_cn} {score} {t2_cn}"

        if not args.dry_run:
            ok, resolved_uid = cal.update_event_by_uid_or_title(
                event_info["calendar_name"], event_info.get("uid"),
                t1_cn, t2_cn, new_title,
            )
            if ok:
                if resolved_uid and resolved_uid != event_info.get("uid"):
                    event_info["uid"] = resolved_uid
                updated_scores += 1
                print(f"  ✅ M{mid}: {new_title}")
            else:
                print(f"  ❌ M{mid}: 更新失败")
        else:
            updated_scores += 1
            print(f"  [DRY] M{mid}: {new_title}")

    # Step 2: Compute standings if group matches have results
    print("\n── 计算积分榜 ──\n")
    standings = compute_standings(state)
    state["standings"] = {
        g: [{"team": t, "pts": p, "gd": gd, "gf": gf}
            for t, p, gd, gf in rows]
        for g, rows in standings.items()
    }

    groups_complete = sum(1 for g, rows in standings.items() if len(rows) > 0)
    print(f"  已有 {groups_complete}/12 组有积分数据")

    # Step 3: Resolve knockout bracket
    print("\n── 更新淘汰赛对阵 ──\n")
    resolved = resolve_bracket(state, standings)

    for mid_str, (new_t1, new_t2) in sorted(resolved.items(), key=lambda x: int(x[0])):
        mid = int(mid_str)
        event_info = state["events"].get(mid_str)
        if not event_info:
            continue

        old_t1 = event_info.get("team1", "")
        old_t2 = event_info.get("team2", "")

        if old_t1 == new_t1 and old_t2 == new_t2:
            continue

        event_info["team1"] = new_t1
        event_info["team2"] = new_t2

        # Build new title
        t1_cn = TEAM_CN.get(new_t1, placeholder_to_cn(new_t1))
        t2_cn = TEAM_CN.get(new_t2, placeholder_to_cn(new_t2))
        m = _find_match(mid)
        stage_cn = STAGE_CN.get(m.stage, m.stage) if m else ""

        score = event_info.get("score")
        if score:
            new_title = f"⚽ {t1_cn} {score} {t2_cn}"
        else:
            new_title = f"⚽ {stage_cn}: {t1_cn} vs {t2_cn}"

        # Re-classify color now that teams are known
        my_teams = set(state.get("my_teams", []))
        hot_teams = set(state.get("hot_teams", []))
        new_color = _classify_knockout(new_t1, new_t2, my_teams, hot_teams)
        old_color = event_info.get("color", "blue")
        old_cal = event_info["calendar_name"]
        new_cal = cal_name_for(new_color)

        if not args.dry_run:
            if new_color != old_color:
                account = _try_resolve_account(args)
                if account:
                    cal.delete_event_by_uid(old_cal, event_info["uid"])
                    _cal_rgb = {n: rgb for n, rgb in [CAL_RED, CAL_YELLOW, CAL_GREEN, CAL_BLUE]}
                    cal.ensure_calendar(new_cal, _cal_rgb.get(new_cal, (0, 20000, 65535)), account)
                    local_date, local_h, local_m_val = get_local_time(
                        m.utc_hour, m.utc_min, m.date_str, tz_offset
                    )
                    year, month, _ = local_date.split("-")
                    day = int(local_date.split("-")[2])
                    end_h = local_h + 2
                    end_day = day
                    if end_h >= 24:
                        end_h -= 24
                        end_day += 1
                    notes = f"{stage_cn} | 北京时间 {fmt_time(local_h, local_m_val)} | {m.venue}"
                    new_uid = cal.add_event(
                        calendar_name=new_cal, title=new_title,
                        start=(int(year), int(month), day, local_h, local_m_val),
                        end=(int(year), int(month), end_day, end_h, local_m_val),
                        location=m.venue, notes=notes,
                    )
                    if new_uid:
                        event_info["uid"] = new_uid
                        event_info["calendar_name"] = new_cal
                        event_info["color"] = new_color
                        color_icon = COLOR_ICON[new_color]
                        updated_brackets += 1
                        print(f"  {color_icon} M{mid}: {new_title} (→{new_cal})")
                    else:
                        print(f"  ❌ M{mid}: 移动日历失败")
                else:
                    ok, resolved_uid = cal.update_event_by_uid_or_title(
                        old_cal, event_info.get("uid"), t1_cn, t2_cn, new_title,
                    )
                    if ok:
                        if resolved_uid and resolved_uid != event_info.get("uid"):
                            event_info["uid"] = resolved_uid
                        updated_brackets += 1
                        print(f"  ✅ M{mid}: {new_title} (保留原日历)")
                    else:
                        print(f"  ❌ M{mid}: 更新失败")
            else:
                ok, resolved_uid = cal.update_event_by_uid_or_title(
                    old_cal, event_info.get("uid"), t1_cn, t2_cn, new_title,
                )
                if ok:
                    if resolved_uid and resolved_uid != event_info.get("uid"):
                        event_info["uid"] = resolved_uid
                    updated_brackets += 1
                    print(f"  ✅ M{mid}: {new_title}")
                else:
                    print(f"  ❌ M{mid}: 更新失败")
        else:
            updated_brackets += 1
            color_tag = f" →{COLOR_ICON[new_color]}" if new_color != old_color else ""
            print(f"  [DRY] M{mid}: {new_title}{color_tag}")

    if not args.dry_run:
        save_state(state)

    if args.ics:
        _export_ics(state, tz_offset)

    print()
    print("=" * 60)
    mode = "[DRY RUN]" if args.dry_run else ""
    print(f"  {mode} 更新完成: {updated_scores} 场比分, {updated_brackets} 场对阵")
    print("=" * 60)


def _find_match(match_id: int) -> Optional[Match]:
    return MATCH_BY_ID.get(match_id)


def _determine_winner(
    score_str: str, team1: str, team2: str,
) -> tuple[Optional[str], Optional[str]]:
    """Determine winner and loser from a knockout score string.
    Supports: "2-1", "1-1(4-3p)", "2-2(3-1p)", "1-1(2-1aet)".
    Returns (winner, loser) or (None, None).
    """
    score_str = score_str.strip()

    if "(" in score_str:
        paren = score_str.split("(")[1].rstrip(")")

        if paren.endswith("p"):
            parts = paren[:-1].strip().split("-")
            if len(parts) == 2:
                try:
                    p1, p2 = int(parts[0].strip()), int(parts[1].strip())
                    return (team1, team2) if p1 > p2 else (team2, team1)
                except ValueError:
                    pass

        elif paren.endswith("aet"):
            parts = paren[:-3].strip().split("-")
            if len(parts) == 2:
                try:
                    a1, a2 = int(parts[0].strip()), int(parts[1].strip())
                    return (team1, team2) if a1 > a2 else (team2, team1)
                except ValueError:
                    pass

        else:
            parts = paren.replace("pen", "").strip().split("-")
            if len(parts) == 2:
                try:
                    p1, p2 = int(parts[0].strip()), int(parts[1].strip())
                    return (team1, team2) if p1 > p2 else (team2, team1)
                except ValueError:
                    pass

    parts = score_str.split("-")
    if len(parts) == 2:
        try:
            g1, g2 = int(parts[0].strip()), int(parts[1].strip())
            if g1 > g2:
                return team1, team2
            elif g2 > g1:
                return team2, team1
        except ValueError:
            pass

    return None, None


def _resolve_winner_loser(
    code: str, winners: dict[int, str], losers: dict[int, str],
) -> str:
    """Resolve a W/L placeholder code to a team name if available."""
    if code.startswith("W"):
        try:
            return winners.get(int(code[1:]), code)
        except ValueError:
            return code
    if code.startswith("L"):
        try:
            return losers.get(int(code[1:]), code)
        except ValueError:
            return code
    return code

# ---------------------------------------------------------------------------
# Standings computation
# ---------------------------------------------------------------------------

def compute_standings(state: dict) -> dict[str, list[tuple[str, int, int, int]]]:
    """Compute group standings from results in state.
    Returns {group: [(team, points, goal_diff, goals_for), ...]} sorted by rank.
    """
    standings: dict[str, dict[str, list[int]]] = {}
    # {group: {team: [pts, gd, gf]}}

    for m in GROUP_MATCHES:
        g = m.group
        if g not in standings:
            standings[g] = {}
        for t in (m.team1, m.team2):
            if t not in standings[g]:
                standings[g][t] = [0, 0, 0]  # pts, gd, gf

    scores = state.get("scores", {})
    for m in GROUP_MATCHES:
        mid_str = str(m.match_id)
        score_str = scores.get(mid_str)
        if not score_str:
            continue

        goals = _parse_score(score_str)
        if goals is None:
            continue

        g1, g2 = goals
        g = m.group
        t1_stats = standings[g][m.team1]
        t2_stats = standings[g][m.team2]

        t1_stats[1] += g1 - g2  # gd
        t1_stats[2] += g1       # gf
        t2_stats[1] += g2 - g1
        t2_stats[2] += g2

        if g1 > g2:
            t1_stats[0] += 3
        elif g1 == g2:
            t1_stats[0] += 1
            t2_stats[0] += 1
        else:
            t2_stats[0] += 3

    result = {}
    for g, teams in sorted(standings.items()):
        rows = [(t, s[0], s[1], s[2]) for t, s in teams.items()]
        rows.sort(key=lambda x: (-x[1], -x[2], -x[3]))
        result[g] = rows

    return result


def _parse_score(score_str: str) -> Optional[tuple[int, int]]:
    """Parse "2-1" or "1-1 (4-3 pen)" → (2, 1) or (1, 1).
    Returns regular-time goals only.
    """
    clean = score_str.strip().split("(")[0].strip()
    parts = clean.split("-")
    if len(parts) != 2:
        return None
    try:
        return int(parts[0].strip()), int(parts[1].strip())
    except ValueError:
        return None

# ---------------------------------------------------------------------------
# Bracket resolution
# ---------------------------------------------------------------------------

def resolve_bracket(
    state: dict,
    standings: dict[str, list[tuple[str, int, int, int]]],
) -> dict[str, tuple[str, str]]:
    """Resolve knockout match team names based on results.
    Returns {match_id_str: (team1, team2)} for matches that can be resolved.
    """
    resolved: dict[str, tuple[str, str]] = {}

    # Build position → team mapping from standings
    pos_map: dict[str, str] = {}  # "1A" → "Mexico", "2A" → "South Africa", "3A" → "..."
    for g, rows in standings.items():
        if len(rows) >= 3:
            scored_matches = sum(1 for m in GROUP_MATCHES
                                 if m.group == g and str(m.match_id) in state.get("scores", {}))
            if scored_matches >= 3:  # at least halfway through group
                if len(rows) >= 1:
                    pos_map[f"1{g}"] = rows[0][0]
                if len(rows) >= 2:
                    pos_map[f"2{g}"] = rows[1][0]
                if len(rows) >= 3:
                    pos_map[f"3{g}"] = rows[2][0]

    # Resolve 3rd-place assignments if all groups complete
    groups_with_3rd = set()
    for g, rows in standings.items():
        scored = sum(1 for m in GROUP_MATCHES
                     if m.group == g and str(m.match_id) in state.get("scores", {}))
        if scored == 6 and len(rows) >= 3:
            groups_with_3rd.add(g)

    if len(groups_with_3rd) == 12:
        third_place_teams = []
        for g in sorted(groups_with_3rd):
            rows = standings[g]
            if len(rows) >= 3:
                third_place_teams.append((g, rows[2]))

        third_place_teams.sort(key=lambda x: (-x[1][1], -x[1][2], -x[1][3]))
        qualifying_groups = frozenset(g for g, _ in third_place_teams[:8])
        assignment = resolve_third_place_assignment(qualifying_groups)

        if assignment:
            for mid, grp in assignment.items():
                pos_map[f"3{grp}_assigned_{mid}"] = pos_map.get(f"3{grp}", f"3{grp}")

            for m in KNOCKOUT_MATCHES:
                if m.match_id in THIRD_PLACE_POOLS:
                    assigned_grp = assignment.get(m.match_id)
                    if assigned_grp and f"3{assigned_grp}" in pos_map:
                        pos_map[f"3_M{m.match_id}"] = pos_map[f"3{assigned_grp}"]

    # Winner/loser resolution from completed knockout matches
    scores = state.get("scores", {})
    events = state.get("events", {})
    winners: dict[int, str] = {}   # match_id → winning team
    losers: dict[int, str] = {}

    for m in KNOCKOUT_MATCHES:
        mid_str = str(m.match_id)
        score_str = scores.get(mid_str)
        if not score_str:
            continue
        event = events.get(mid_str, {})
        t1 = event.get("team1", m.team1)
        t2 = event.get("team2", m.team2)

        if t1 not in TEAM_CN or t2 not in TEAM_CN:
            continue

        goals = _parse_score(score_str)
        if goals is None:
            continue

        g1, g2 = goals
        if g1 > g2:
            winners[m.match_id] = t1
            losers[m.match_id] = t2
        elif g2 > g1:
            winners[m.match_id] = t2
            losers[m.match_id] = t1
        else:
            pen_match = score_str.strip().split("(")
            if len(pen_match) > 1:
                pen = pen_match[1].rstrip(")")
                pen_parts = pen.replace("pen", "").strip().split("-")
                if len(pen_parts) == 2:
                    try:
                        p1, p2 = int(pen_parts[0].strip()), int(pen_parts[1].strip())
                        if p1 > p2:
                            winners[m.match_id] = t1
                            losers[m.match_id] = t2
                        else:
                            winners[m.match_id] = t2
                            losers[m.match_id] = t1
                    except ValueError:
                        pass

    # Now resolve each knockout match
    for m in KNOCKOUT_MATCHES:
        t1_resolved = _resolve_code(m.team1, pos_map, winners, losers, m.match_id)
        t2_resolved = _resolve_code(m.team2, pos_map, winners, losers, m.match_id)

        if t1_resolved != m.team1 or t2_resolved != m.team2:
            mid_str = str(m.match_id)
            event = events.get(mid_str, {})
            old_t1 = event.get("team1", m.team1)
            old_t2 = event.get("team2", m.team2)

            if t1_resolved != old_t1 or t2_resolved != old_t2:
                resolved[mid_str] = (t1_resolved, t2_resolved)

    return resolved


def _resolve_code(
    code: str,
    pos_map: dict[str, str],
    winners: dict[int, str],
    losers: dict[int, str],
    current_match_id: int,
) -> str:
    """Resolve a placeholder code to a team name if possible."""
    if code in TEAM_CN:
        return code

    if code.startswith("W"):
        mid = int(code[1:])
        return winners.get(mid, code)

    if code.startswith("L"):
        mid = int(code[1:])
        return losers.get(mid, code)

    # Position codes: "1A", "2C"
    if len(code) == 2 and code[0] in "12" and code[1].isalpha():
        return pos_map.get(code, code)

    # Third-place codes: "3A/B/C/D/F"
    if code.startswith("3") and "/" in code:
        key = f"3_M{current_match_id}"
        if key in pos_map:
            return pos_map[key]
        return code

    return code

# ---------------------------------------------------------------------------
# Action: add-knockout
# ---------------------------------------------------------------------------

def run_add_knockout(args: argparse.Namespace) -> None:
    """Add knockout stage matches (32 matches) to macOS Calendar."""
    state = load_state()
    if not state:
        state = {
            "my_teams": [],
            "hot_teams": sorted(DEFAULT_HOT_TEAMS),
            "timezone_offset": args.timezone,
            "events": {},
            "scores": {},
            "standings": {},
        }

    tz_offset = state.get("timezone_offset", 8)
    my_teams = set(state.get("my_teams", []))
    hot_teams = set(state.get("hot_teams", []))

    print("=" * 60)
    print("2026 FIFA 世界杯 — 添加淘汰赛赛程 (32场)")
    print("=" * 60)
    print()

    if args.dry_run:
        print("  [DRY RUN] 仅预览，不写入日历\n")

    if not args.dry_run:
        account = _resolve_account(args)
        for name, rgb in [CAL_RED, CAL_YELLOW, CAL_GREEN]:
            cal.ensure_calendar(name, rgb, account)

    counts = {"created": 0, "skipped": 0}

    for m in KNOCKOUT_MATCHES:
        mid_str = str(m.match_id)
        existing = state["events"].get(mid_str)

        local_date, local_h, local_m_val = get_local_time(
            m.utc_hour, m.utc_min, m.date_str, tz_offset
        )
        time_str = fmt_time(local_h, local_m_val)
        stage_cn = STAGE_CN.get(m.stage, m.stage)

        resolved_t1 = existing.get("team1", m.team1) if existing else m.team1
        resolved_t2 = existing.get("team2", m.team2) if existing else m.team2

        t1_cn = TEAM_CN.get(resolved_t1, placeholder_to_cn(resolved_t1))
        t2_cn = TEAM_CN.get(resolved_t2, placeholder_to_cn(resolved_t2))

        if existing and existing.get("uid"):
            print(
                f"⏭️ [M{m.match_id}/104] {stage_cn}: "
                f"{t1_cn} vs {t2_cn} | 已存在"
            )
            counts["skipped"] += 1
            continue

        color = _classify_knockout(
            resolved_t1, resolved_t2, my_teams, hot_teams, default="green"
        )
        target_cal = cal_name_for(color)

        score = existing.get("score") if existing else None
        if score:
            title = f"⚽ {t1_cn} {score} {t2_cn}"
        else:
            title = f"⚽ {stage_cn}: {t1_cn} vs {t2_cn}"

        notes = f"{stage_cn} | 北京时间 {time_str} | {m.venue}"

        icon = COLOR_ICON[color]
        print(
            f"{icon} [M{m.match_id}/104] {stage_cn}: "
            f"{t1_cn} vs {t2_cn} | 北京 {local_date} {time_str}"
        )

        if not args.dry_run:
            year, month, _ = local_date.split("-")
            day = int(local_date.split("-")[2])

            end_min = local_m_val + 30
            end_h = local_h + 2
            end_day = day
            if end_min >= 60:
                end_min -= 60
                end_h += 1
            if end_h >= 24:
                end_h -= 24
                end_day += 1

            uid = cal.add_event(
                calendar_name=target_cal,
                title=title,
                start=(int(year), int(month), day, local_h, local_m_val),
                end=(int(year), int(month), end_day, end_h, end_min),
                location=m.venue,
                notes=notes,
            )
            if uid:
                counts["created"] += 1
                state["events"][mid_str] = {
                    "match_id": m.match_id,
                    "stage": m.stage,
                    "calendar_name": target_cal,
                    "color": color,
                    "uid": uid,
                    "team1": resolved_t1,
                    "team2": resolved_t2,
                    "score": score,
                }
        else:
            counts["created"] += 1

    if not args.dry_run:
        save_state(state)

    print()
    print("=" * 60)
    mode = "[DRY RUN] " if args.dry_run else ""
    print(f"  {mode}完成! 新增 {counts['created']} 场, 已存在 {counts['skipped']} 场")
    print("=" * 60)

# ---------------------------------------------------------------------------
# Action: update-scores
# ---------------------------------------------------------------------------

def run_update_scores(args: argparse.Namespace) -> None:
    """Update match scores from inline args (73:0-2) or --results-json."""
    state = load_state()
    if not state:
        print("ERROR: 未找到 calendar_state.json，请先运行 init")
        sys.exit(1)

    tz_offset = state.get("timezone_offset", 8)

    results: dict[str, dict] = {}
    if args.extra_args:
        for arg in args.extra_args:
            if ":" not in arg:
                print(f"ERROR: 无效格式 '{arg}'，应为 match_id:score (如 73:0-2)")
                sys.exit(1)
            mid_str, score = arg.split(":", 1)
            results[mid_str] = {"score": score}
    elif args.results_json:
        with open(args.results_json, "r", encoding="utf-8") as f:
            results = json.load(f)
    else:
        print("ERROR: 请提供比分参数 (如 73:0-2) 或 --results-json")
        sys.exit(1)

    print("=" * 60)
    print("2026 FIFA 世界杯 — 更新比分")
    print("=" * 60)
    print()

    if args.dry_run:
        print("  [DRY RUN] 仅预览，不写入日历\n")

    updated = 0

    for mid_str, result_data in sorted(results.items(), key=lambda x: int(x[0])):
        mid = int(mid_str)
        score = result_data.get("score") if isinstance(result_data, dict) else str(result_data)
        if not score:
            continue

        match = MATCH_BY_ID.get(mid)
        if not match:
            print(f"  ⚠️  M{mid}: 未找到比赛数据")
            continue

        event_info = state["events"].get(mid_str)
        if not event_info:
            print(f"  ⚠️  M{mid}: 日历中无此事件，跳过")
            continue

        old_score = event_info.get("score")
        if old_score == score:
            continue

        event_info["score"] = score
        state["scores"][mid_str] = score

        t1 = event_info.get("team1", match.team1)
        t2 = event_info.get("team2", match.team2)
        t1_cn = TEAM_CN.get(t1, placeholder_to_cn(t1))
        t2_cn = TEAM_CN.get(t2, placeholder_to_cn(t2))
        new_title = f"⚽ {t1_cn} {score} {t2_cn}"

        local_date, local_h, local_m_val = get_local_time(
            match.utc_hour, match.utc_min, match.date_str, tz_offset
        )
        if match.stage == "group":
            stage_label = f"{match.group}组"
        else:
            stage_label = STAGE_CN.get(match.stage, match.stage)
        new_notes = f"{stage_label} | 北京时间 {fmt_time(local_h, local_m_val)} | {match.venue} | {score}"

        if not args.dry_run:
            ok, resolved_uid = cal.update_event_by_uid_or_title(
                event_info["calendar_name"], event_info.get("uid"),
                t1_cn, t2_cn, new_title, new_notes,
            )
            if ok:
                if resolved_uid and resolved_uid != event_info.get("uid"):
                    event_info["uid"] = resolved_uid
                updated += 1
                print(f"  ✅ M{mid}: {new_title}")
            else:
                print(f"  ❌ M{mid}: 更新失败")
        else:
            updated += 1
            print(f"  [DRY] M{mid}: {new_title}")

    if not args.dry_run:
        save_state(state)

    print()
    print("=" * 60)
    mode = "[DRY RUN] " if args.dry_run else ""
    print(f"  {mode}完成! 更新 {updated} 场比分")
    print("=" * 60)

# ---------------------------------------------------------------------------
# Action: update-bracket
# ---------------------------------------------------------------------------

def run_update_bracket(args: argparse.Namespace) -> None:
    """After a round completes, fill in next round team names from results."""
    state = load_state()
    if not state:
        print("ERROR: 未找到 calendar_state.json，请先运行 init")
        sys.exit(1)

    if not args.extra_args:
        print("ERROR: 请指定轮次，如: update-bracket R32")
        sys.exit(1)

    round_name = args.extra_args[0].upper()
    if round_name not in NEXT_ROUNDS:
        print(f"ERROR: 无效的轮次 '{round_name}'")
        print(f"  可选: {', '.join(NEXT_ROUNDS.keys())}")
        sys.exit(1)

    tz_offset = state.get("timezone_offset", 8)
    my_teams = set(state.get("my_teams", []))
    hot_teams = set(state.get("hot_teams", []))
    stage_label = STAGE_CN.get(round_name, round_name)

    print("=" * 60)
    print(f"2026 FIFA 世界杯 — {stage_label} 完赛 → 填充下一轮对阵")
    print("=" * 60)
    print()

    if args.dry_run:
        print("  [DRY RUN] 仅预览，不更新日历\n")

    # Step 1: determine winners/losers for the given round
    round_matches = [m for m in KNOCKOUT_MATCHES if m.stage == round_name]
    winners: dict[int, str] = {}
    losers: dict[int, str] = {}
    incomplete = []

    print(f"── {stage_label} 赛果 ──\n")
    for m in round_matches:
        mid_str = str(m.match_id)
        score = state.get("scores", {}).get(mid_str)
        if not score:
            incomplete.append(m.match_id)
            continue

        event = state["events"].get(mid_str, {})
        t1 = event.get("team1", m.team1)
        t2 = event.get("team2", m.team2)

        if t1 not in TEAM_CN or t2 not in TEAM_CN:
            incomplete.append(m.match_id)
            continue

        winner, loser = _determine_winner(score, t1, t2)
        if winner:
            winners[m.match_id] = winner
            losers[m.match_id] = loser
            t1_cn = TEAM_CN[t1]
            t2_cn = TEAM_CN[t2]
            winner_cn = TEAM_CN[winner]
            print(f"  ✅ M{m.match_id}: {t1_cn} {score} {t2_cn} → 晋级: {winner_cn}")
        else:
            incomplete.append(m.match_id)
            t1_cn = TEAM_CN.get(t1, t1)
            t2_cn = TEAM_CN.get(t2, t2)
            print(f"  ⚠️  M{m.match_id}: {t1_cn} {score} {t2_cn} — 无法判断胜负")

    if incomplete:
        ids = ", ".join(f"M{x}" for x in incomplete)
        print(f"\n  ⚠️  {len(incomplete)} 场比赛未完赛或无法判定: {ids}")
        print(f"  仅更新已确定的对阵\n")

    if not winners:
        print("\n  没有可用的晋级结果")
        return

    # Step 2: update next round matches
    next_stages = NEXT_ROUNDS[round_name]
    next_matches = [m for m in KNOCKOUT_MATCHES if m.stage in next_stages]

    print(f"\n── 填充下一轮对阵 ──\n")
    updated = 0

    for m in next_matches:
        mid_str = str(m.match_id)
        event_info = state["events"].get(mid_str, {})

        old_t1 = event_info.get("team1", m.team1)
        old_t2 = event_info.get("team2", m.team2)

        new_t1 = _resolve_winner_loser(m.team1, winners, losers)
        new_t2 = _resolve_winner_loser(m.team2, winners, losers)

        if new_t1 == m.team1 and old_t1 != m.team1:
            new_t1 = old_t1
        if new_t2 == m.team2 and old_t2 != m.team2:
            new_t2 = old_t2

        if new_t1 == old_t1 and new_t2 == old_t2:
            continue

        t1_cn = TEAM_CN.get(new_t1, placeholder_to_cn(new_t1))
        t2_cn = TEAM_CN.get(new_t2, placeholder_to_cn(new_t2))
        m_stage_cn = STAGE_CN.get(m.stage, m.stage)

        score = event_info.get("score")
        if score:
            new_title = f"⚽ {t1_cn} {score} {t2_cn}"
        else:
            new_title = f"⚽ {m_stage_cn}: {t1_cn} vs {t2_cn}"

        new_color = _classify_knockout(new_t1, new_t2, my_teams, hot_teams, default="green")
        old_color = event_info.get("color", "green")
        old_cal = event_info.get("calendar_name", cal_name_for("green"))
        new_cal = cal_name_for(new_color)

        if not args.dry_run:
            if new_color != old_color and event_info.get("uid"):
                cal.delete_event_by_uid(old_cal, event_info["uid"])
                account = _resolve_account(args)
                _cal_rgb = dict([CAL_RED, CAL_YELLOW, CAL_GREEN, CAL_BLUE])
                cal.ensure_calendar(new_cal, _cal_rgb.get(new_cal, (0, 45000, 0)), account)
                local_date, local_h, local_m_val = get_local_time(
                    m.utc_hour, m.utc_min, m.date_str, tz_offset
                )
                year, month, _ = local_date.split("-")
                day = int(local_date.split("-")[2])
                end_min = local_m_val + 30
                end_h = local_h + 2
                end_day = day
                if end_min >= 60:
                    end_min -= 60
                    end_h += 1
                if end_h >= 24:
                    end_h -= 24
                    end_day += 1
                notes = f"{m_stage_cn} | 北京时间 {fmt_time(local_h, local_m_val)} | {m.venue}"
                new_uid = cal.add_event(
                    calendar_name=new_cal, title=new_title,
                    start=(int(year), int(month), day, local_h, local_m_val),
                    end=(int(year), int(month), end_day, end_h, end_min),
                    location=m.venue, notes=notes,
                )
                if new_uid:
                    event_info["uid"] = new_uid
                    event_info["calendar_name"] = new_cal
                    event_info["color"] = new_color
                    updated += 1
                    print(f"  {COLOR_ICON[new_color]} M{m.match_id}: {new_title} (→{new_cal})")
                else:
                    print(f"  ❌ M{m.match_id}: 移动日历失败")
            elif event_info.get("uid"):
                ok, resolved_uid = cal.update_event_by_uid_or_title(
                    old_cal, event_info.get("uid"), t1_cn, t2_cn, new_title,
                )
                if ok:
                    if resolved_uid and resolved_uid != event_info.get("uid"):
                        event_info["uid"] = resolved_uid
                    updated += 1
                    print(f"  ✅ M{m.match_id}: {new_title}")
                else:
                    print(f"  ❌ M{m.match_id}: 更新失败")
            else:
                updated += 1

            event_info["team1"] = new_t1
            event_info["team2"] = new_t2
            state["events"][mid_str] = event_info
        else:
            updated += 1
            color_tag = f" →{COLOR_ICON[new_color]}" if new_color != old_color else ""
            print(f"  [DRY] M{m.match_id}: {new_title}{color_tag}")

    if not args.dry_run:
        save_state(state)

    print()
    print("=" * 60)
    mode = "[DRY RUN] " if args.dry_run else ""
    print(f"  {mode}完成! 更新 {updated} 场对阵")
    print("=" * 60)

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

ACTIONS = {
    "init": run_init,
    "update": run_update,
    "add-knockout": run_add_knockout,
    "update-scores": run_update_scores,
    "update-bracket": run_update_bracket,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="2026 FIFA World Cup — macOS Calendar Manager"
    )
    parser.add_argument(
        "action", choices=ACTIONS.keys(),
        help=(
            "init: write all 104 matches; update: refresh scores & bracket; "
            "add-knockout: add knockout events; "
            "update-scores: update scores (73:0-2 ...); "
            "update-bracket: fill next round (R32/R16/QF/SF)"
        ),
    )
    parser.add_argument(
        "extra_args", nargs="*", default=[],
        help="Scores (73:0-2) for update-scores, or round name (R32) for update-bracket",
    )
    parser.add_argument(
        "--my-teams", nargs="+", default=None,
        help="Favorite teams to mark RED (Chinese or English names)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview without writing to calendar",
    )
    parser.add_argument(
        "--yellow-max", type=int, default=3,
        help="Max yellow (hot) matches per day (default: 3)",
    )
    parser.add_argument(
        "--timezone", type=int, default=8,
        help="UTC offset for local time (default: 8 for Beijing)",
    )
    parser.add_argument(
        "--results-json", type=str, default=None,
        help="Path to JSON file with match results (for update action)",
    )
    parser.add_argument(
        "--ics", action="store_true",
        help="Export as .ics file instead of writing to macOS Calendar (cross-platform)",
    )
    parser.add_argument(
        "--account", type=str, default=None,
        help="Target calendar account name (e.g. 'iCloud'). Auto-detected if omitted.",
    )
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    ACTIONS[args.action](args)


if __name__ == "__main__":
    main()
