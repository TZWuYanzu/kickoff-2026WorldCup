# worldcup-calendar

2026 FIFA 世界杯全部 104 场比赛一键写入系统日历，支持比分实时更新和淘汰赛对阵推演。

## 功能

- 72 场小组赛 + 32 场淘汰赛，一条命令全部写入
- 四色分类：红色(我的主队) / 黄色(热门) / 绿色(一般) / 蓝色(淘汰赛)
- 增量更新：只修改有变化的事件，不删除重建
- 比分更新后日历标题变为 `⚽ 墨西哥 2-0 南非`
- 小组赛结束后自动推演淘汰赛对阵

## 平台支持

| 平台 | 方式 |
|------|------|
| macOS / iOS | 直接写入 Calendar.app，iCloud 自动同步到 iPhone |
| Windows / Android / 其他 | 导出 `.ics` 文件，双击导入任意日历应用 |

## 快速开始

### Claude Code Skill（推荐）

```
/worldcup-calendar                    # 写入全部赛程
/worldcup-calendar 我喜欢德国和法国    # 标记关注球队
/worldcup-calendar 更新比分            # 抓取最新比分并更新
```

### 命令行

```bash
# macOS：直接写入系统日历
python3 add_to_calendar.py init
python3 add_to_calendar.py init --my-teams Germany France

# 跨平台：导出 .ics 文件
python3 add_to_calendar.py init --ics

# 更新比分
python3 add_to_calendar.py update
python3 add_to_calendar.py update --ics    # 同时更新 .ics 文件
```

## 更新比分

通过 Skill 自动获取（WebSearch/WebFetch），或手动创建 `latest_results.json`：

```json
{
  "1": {"team1": "Mexico", "team2": "South Africa", "score": "2-0"},
  "2": {"team1": "South Korea", "team2": "Czech Republic", "score": "2-1"}
}
```

```bash
python3 add_to_calendar.py update
```

## 系统要求

- Python 3.10+，无第三方依赖
- macOS 直接写入需要 Calendar.app
- 跨平台使用 `--ics` 模式，无系统限制

## License

MIT
