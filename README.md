# worldcup-calendar

2026 FIFA 世界杯全部 104 场比赛一键写入系统日历，支持比分实时更新和淘汰赛对阵推演。

## 功能

- 72 场小组赛 + 32 场淘汰赛，一条命令全部写入
- 四色分类：红色(我的主队) / 黄色(热门) / 绿色(一般) / 蓝色(淘汰赛)
- 增量更新：只修改有变化的事件，不删除重建
- 比分更新后日历标题变为 `⚽ 墨西哥 2-0 南非`
- 小组赛结束后自动推演淘汰赛对阵

## 使用方式

### macOS 用户

直接写入系统日历，通过 iCloud 自动同步到 iPhone/iPad：

```bash
# 写入全部 104 场比赛
python3 add_to_calendar.py init

# 指定关注球队（标红）
python3 add_to_calendar.py init --my-teams Germany France

# 更新比分（比赛开始后）
python3 add_to_calendar.py update

# 多账户用户：指定日历账户
python3 add_to_calendar.py init --account iCloud
```

首次运行需要授权 Calendar.app 访问权限（系统设置 > 隐私与安全 > 自动化）。

> **多账户提示**：如果你的 Calendar.app 登录了多个账户（iCloud、Google、Exchange 等），程序会自动选择 iCloud 账户。如需写入其他账户，使用 `--account` 参数指定。

### Windows / Linux / Android 用户

通过导出 `.ics` 文件导入到任意日历应用：

```bash
# 导出 .ics 文件
python3 add_to_calendar.py init --ics

# 更新比分后重新导出
python3 add_to_calendar.py update --ics
```

导出后双击 `worldcup2026.ics` 即可导入到系统日历。各平台操作：

| 平台 | 导入方式 |
|------|---------|
| Windows | 双击 .ics 文件 → Outlook / Windows 日历自动打开导入 |
| Android | 将 .ics 发送到手机 → 点击打开 → Google 日历导入 |
| iOS（无 iCloud） | 将 .ics 通过 AirDrop/邮件发到手机 → 点击导入 |
| Google Calendar | 打开 Google Calendar 网页 → 设置 → 导入 .ics 文件 |

更新比分后重新执行 `--ics` 导出并再次导入，日历会自动覆盖旧事件（通过 UID 去重）。

### Claude Code Skill（推荐）

在 Claude Code 中使用自然语言操作：

```
/worldcup-calendar                    # 写入全部赛程
/worldcup-calendar 我喜欢德国和法国    # 标记关注球队
/worldcup-calendar 更新比分            # 自动抓取最新比分并更新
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
