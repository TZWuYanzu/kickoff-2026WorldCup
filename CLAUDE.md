# worldcup-calendar

2026 FIFA 世界杯 macOS 日历管理工具，作为 Claude Code Skill 使用。

## 项目结构

- `add_to_calendar.py` — CLI 入口，两个命令: `init`（写入全部104场）、`update`（更新比分+对阵）
- `match_data.py` — 比赛数据（72场小组赛 + 32场淘汰赛）、球队中英文映射、淘汰赛对阵规则
- `calendar_engine.py` — macOS Calendar.app 操作引擎（通过 AppleScript）
- `.claude/commands/worldcup-calendar.md` — Skill 指令文件

## 运行方式

```bash
python3 add_to_calendar.py init --my-teams Germany France
python3 add_to_calendar.py update --results-json latest_results.json
```

## 关键数据文件

- `calendar_state.json` — 运行时生成，保存日历事件 UID 与比赛的映射关系，update 依赖此文件
- `latest_results.json` — 比赛结果文件，由 Skill 自动生成或用户手动提供

## 注意事项

- 需要 macOS 环境（依赖 Calendar.app + AppleScript）
- Python 3.10+，无第三方依赖
- 日历通过 iCloud 自动同步到 iOS 设备
