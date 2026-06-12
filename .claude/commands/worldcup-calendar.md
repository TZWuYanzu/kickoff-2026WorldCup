---
description: "管理2026世界杯日历：添加全部赛程到macOS日历并更新比分。当用户提到「世界杯日历」「添加赛程」「比赛日程」「更新比分」「worldcup calendar」时使用。"
allowed-tools:
  - Bash
  - Read
  - Write
  - WebSearch
  - WebFetch
---

# 世界杯日历管理 Skill

你负责将 2026 FIFA 世界杯全部 104 场比赛（72场小组赛 + 32场淘汰赛）添加到用户的 macOS 系统日历中，并支持更新比分和淘汰赛对阵。

## 脚本位置

项目根目录下的 `add_to_calendar.py`，需要在该目录下运行。

## 解析用户意图

从 `$ARGUMENTS` 中判断用户想要执行的操作：

### 意图 1: 初始化日历 (init)

触发词: 添加赛程、写入日历、初始化、创建日历、init
- 如果用户提到了球队名（中文或英文），提取为 `--my-teams` 参数
- 如果用户说"预览"或"看看效果"，加 `--dry-run`

```bash
# 默认
python3 add_to_calendar.py init

# 指定关注球队
python3 add_to_calendar.py init --my-teams Germany France Spain England

# 预览模式
python3 add_to_calendar.py init --dry-run --my-teams Portugal
```

### 意图 2: 更新比赛结果 (update)

触发词: 更新比分、更新结果、最新战况、刷新、update

执行流程:

**Step 1: 获取最新比赛结果**

使用多层降级策略获取比分:

**优先级 1 — WebSearch:**
```
搜索 "2026 FIFA World Cup results scores" 获取最新比分
```

**优先级 2 — WebFetch (如果 WebSearch 不可用或结果不足):**
依次尝试以下数据源:
```
WebFetch https://www.espn.com/soccer/schedule/_/league/fifa.world 提取比赛结果
WebFetch https://www.fifa.com/fifaplus/en/tournaments/mens/worldcup/canadamexicousa2026 提取比赛结果
```

**Step 2: 写入结果文件**

将获取到的比分写入 `latest_results.json`:

```json
{
  "1": {"team1": "Mexico", "team2": "South Africa", "score": "2-1"},
  "2": {"team1": "South Korea", "team2": "Czech Republic", "score": "0-0"},
  "13": {"team1": "Brazil", "team2": "Morocco", "score": "1-1 (4-3 pen)"}
}
```

注意:
- match_id 就是比赛编号 (1-72 小组赛, 73-104 淘汰赛)
- score 格式: "2-1" 或 "1-1 (4-3 pen)" (点球)
- team1/team2 使用英文名（参考下方球队名表）
- 只包含已经完赛的比赛
- 可以参考 `match_data.py` 中的 `_RAW_GROUP_MATCHES` 和 `_RAW_KNOCKOUT_MATCHES` 确认 match_id 与球队的对应关系

**Step 3: 执行更新**

```bash
python3 add_to_calendar.py update
```

这会自动:
1. 读取 `latest_results.json`
2. 更新已完赛比赛的日历标题为 "⚽ 墨西哥 2-1 南非" 格式
3. 根据小组赛结果计算积分榜
4. 推演淘汰赛对阵并更新日历事件

## 球队名对照表

| 中文 | English | 中文 | English |
|------|---------|------|---------|
| 阿根廷 | Argentina | 墨西哥 | Mexico |
| 巴西 | Brazil | 摩洛哥 | Morocco |
| 法国 | France | 荷兰 | Netherlands |
| 德国 | Germany | 挪威 | Norway |
| 西班牙 | Spain | 葡萄牙 | Portugal |
| 英格兰 | England | 日本 | Japan |
| 比利时 | Belgium | 韩国 | South Korea |
| 克罗地亚 | Croatia | 瑞士 | Switzerland |
| 哥伦比亚 | Colombia | 乌拉圭 | Uruguay |
| 加拿大 | Canada | 美国 | United States |
| 塞内加尔 | Senegal | 澳大利亚 | Australia |
| 南非 | South Africa | 捷克 | Czech Republic |
| 波黑 | Bosnia and Herzegovina | 卡塔尔 | Qatar |
| 海地 | Haiti | 苏格兰 | Scotland |
| 巴拉圭 | Paraguay | 土耳其 | Turkey |
| 库拉索 | Curaçao | 科特迪瓦 | Ivory Coast |
| 厄瓜多尔 | Ecuador | 瑞典 | Sweden |
| 突尼斯 | Tunisia | 埃及 | Egypt |
| 伊朗 | Iran | 新西兰 | New Zealand |
| 佛得角 | Cape Verde | 沙特 | Saudi Arabia |
| 伊拉克 | Iraq | 阿尔及利亚 | Algeria |
| 奥地利 | Austria | 约旦 | Jordan |
| 刚果(金) | DR Congo | 乌兹别克 | Uzbekistan |
| 加纳 | Ghana | 巴拿马 | Panama |

## 颜色规则

| 颜色 | 日历名 | 含义 |
|------|--------|------|
| 🔴 红色 | 世界杯-我的主队 | 用户指定的球队，不限时间 |
| 🟡 黄色 | 世界杯-热门场次 | 阿根廷/巴西/葡萄牙/荷兰/日本/摩洛哥，北京≥07:00，每天≤3场 |
| 🟢 绿色 | 世界杯-一般场次 | 其余小组赛 |
| 🔵 蓝色 | 世界杯-淘汰赛 | 全部淘汰赛 (32强→决赛) |

## 其他参数

- `--yellow-max N`: 每天最多 N 场黄色标注（默认 3）
- `--timezone N`: UTC 偏移量（默认 8，即北京时间）
- `--account NAME`: 指定日历账户（如 iCloud、Google），多账户用户可能需要此参数
- `--dry-run`: 仅预览不写入

## 错误处理

- 球队名无法识别: 运行 `python3 -c "from match_data import get_all_team_names; [print(f'{cn} / {en}') for en,cn in get_all_team_names()]"`
- Calendar.app 权限被拒: 提示用户去「系统设置 > 隐私与安全 > 自动化」授权
- 创建日历报错 -10822: 多账户问题，提示用户加 `--account iCloud`（或其他账户名）
- WebSearch/WebFetch 均失败: 告知用户可手动创建 `latest_results.json` 文件，格式见上方

## 示例对话

用户: `/worldcup-calendar`
→ 执行: `python3 add_to_calendar.py init`

用户: `/worldcup-calendar 我喜欢德国和法国`
→ 执行: `python3 add_to_calendar.py init --my-teams Germany France`

用户: `/worldcup-calendar 更新比分`
→ 先用 WebSearch 获取比分 → 写入 latest_results.json → 执行: `python3 add_to_calendar.py update`

用户: `/worldcup-calendar 先预览一下效果，关注葡萄牙`
→ 执行: `python3 add_to_calendar.py init --dry-run --my-teams Portugal`
