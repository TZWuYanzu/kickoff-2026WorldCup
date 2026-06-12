# ⚽ worldcup-calendar

一键将 2026 FIFA 世界杯全部 104 场比赛写入 macOS 日历，通过 iCloud 自动同步到 iPhone。

支持三色标注小组赛 + 蓝色淘汰赛，赛事进行中可更新比分和淘汰赛对阵。

## 功能

- **一键写入 104 场比赛**: 72 场小组赛 + 32 场淘汰赛（32强→决赛）
- **三色标注**: 红色（我的主队）、黄色（热门场次）、绿色（一般）、蓝色（淘汰赛）
- **自动同步 iOS**: 写入 macOS Calendar.app，通过 iCloud 同步到 iPhone/iPad
- **更新比分**: 已完赛的比赛自动更新标题为 "⚽ 墨西哥 2-1 南非"
- **推演对阵**: 根据小组赛结果自动计算积分榜，推演淘汰赛对阵并更新日历

## 快速开始

### 作为 Claude Code Skill 使用（推荐）

```bash
cd worldcup-calendar
claude

# 在 Claude Code 中输入:
/worldcup-calendar                        # 写入全部赛程
/worldcup-calendar 我喜欢德国和法国        # 标记关注球队
/worldcup-calendar 更新比分                # 获取最新比分并更新日历
```

### 命令行直接使用

```bash
# 初始化：写入全部 104 场比赛
python3 add_to_calendar.py init

# 指定关注球队（标红）
python3 add_to_calendar.py init --my-teams Germany France Spain England

# 预览模式（不写入日历）
python3 add_to_calendar.py init --dry-run

# 更新比分（需要先准备 latest_results.json）
python3 add_to_calendar.py update
```

## 颜色规则

| 颜色 | 日历名 | 含义 |
|------|--------|------|
| 🔴 红色 | 世界杯-我的主队 | 用户指定的关注球队 |
| 🟡 黄色 | 世界杯-热门场次 | 阿根廷/巴西/葡萄牙/荷兰/日本/摩洛哥，北京时间 ≥ 07:00 |
| 🟢 绿色 | 世界杯-一般场次 | 其余小组赛 |
| 🔵 蓝色 | 世界杯-淘汰赛 | 全部淘汰赛（32强→16强→1/4→半决赛→决赛） |

## 更新比分

当比赛开始后，使用 Skill 自动获取比分:

```
/worldcup-calendar 更新比分
```

Skill 会自动通过 WebSearch 搜索最新比分，写入结果文件，然后更新日历。

也可以手动创建 `latest_results.json`:

```json
{
  "1": {"team1": "Mexico", "team2": "South Africa", "score": "2-1"},
  "2": {"team1": "South Korea", "team2": "Czech Republic", "score": "0-0"}
}
```

然后运行:

```bash
python3 add_to_calendar.py update
```

## 淘汰赛对阵

淘汰赛初始写入时使用占位标题:

```
⚽ 32强赛: A组第1 vs 最佳第3(C/E/F/H/I)
⚽ 16强赛: M73胜者 vs M76胜者
⚽ 决赛: M101胜者 vs M102胜者
```

执行 `update` 后，已确定的对阵会更新为实际球队名:

```
⚽ 32强赛: 墨西哥 vs 瑞士
⚽ 16强赛: 法国 vs 德国
⚽ 法国 2-1 德国
```

## 系统要求

- macOS（依赖 Calendar.app）
- Python 3.10+（无第三方依赖）
- Claude Code（使用 Skill 功能时）
- iCloud 日历（自动同步到 iOS）

## 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--my-teams` | 无 | 关注球队，支持中英文 |
| `--dry-run` | false | 仅预览不写入 |
| `--yellow-max` | 3 | 每天最多几场黄色标注 |
| `--timezone` | 8 | UTC 偏移量（8 = 北京时间） |
| `--results-json` | latest_results.json | 比赛结果文件路径 |

## License

MIT
