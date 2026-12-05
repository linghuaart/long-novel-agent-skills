# long-novel-agent-skills

面向 **30 万—100 万字中文商业中长篇小说** 的工业化 Agent Skills 与零依赖本地工程工具套件，覆盖从「立项建圣经 → 防失忆多卷完稿 → 版权衍生资产包 → 零 PIL 商业书封/切片视觉 → 多平台合规首发」的完整闭环。

这套工具与工作流诞生于一部真实完稿的 **67.29 万字 / 10 卷 / 240 章** 法务审计悬疑商战长篇实战：全书 **28 条核心伏笔 100% 闭环、30 项易漂移错别名 0 命中、0 元信息泄漏**，并已完成多平台首发物料生产与实盘上架验证。

---

## 包含的 2 个可组合 Skills

采用上游生产与下游首发解耦设计，按需触发，互不污染上下文：

| Skill | 定位 | 内置可运行工具（纯 Python 标准库） | 适用场景 |
| :--- | :--- | :--- | :--- |
| **[`long-novel-factory`](./skills/long-novel-factory/SKILL.md)** | 30–100 万字商业长篇防失忆生产与衍生资产工厂 | [`novel_ops.py`](./skills/long-novel-factory/scripts/novel_ops.py) | 市场扫榜 3 选 1 立项、搭建六层故事圣经、双轨写稿/精修、卷末回归审计、全本 TXT/DOCX 打包、短剧/AI 漫剧/有声书 Pitch 包 |
| **[`novel-multi-channel-launch`](./skills/novel-multi-channel-launch/SKILL.md)** | 网文多渠道合规首发、商业书封/切片视觉与冷启动 | [`render_launch_visuals.py`](./skills/novel-multi-channel-launch/scripts/render_launch_visuals.py) | 600×800 书封与 1080×1440 小红书 3:4 卡片零 PIL 渲染、多平台建书发章状态机、2026 平台审核/AI 标识/前台可见性核验 |

---

## 快速安装

### 方式一：通过 `skills` CLI 安装（推荐）
```bash
npx skills add linghuaart/long-novel-agent-skills
```

### 方式二：手动复制到你的 Agent 工作区
支持 Antigravity（`.agents/skills/`）、Claude Code（`.claude/skills/`）、Codex（`.codex/skills/`）等标准 `SKILL.md` 生态：

```bash
git clone https://github.com/linghuaart/long-novel-agent-skills.git
cp -r long-novel-agent-skills/skills/long-novel-factory <你的项目>/.agents/skills/
cp -r long-novel-agent-skills/skills/novel-multi-channel-launch <你的项目>/.agents/skills/
```

---

## 内置 CLI 工具实操示例

两个脚本均采用 **Python 3 标准库实现（零 `pip install` 依赖）**，开箱即跑：

### 1. `novel_ops.py`：长篇脚手架、防失忆质检与打包

```bash
# 1) 一键初始化标准 01–06 目录与空白 JSON/Markdown 账本骨架
python3 skills/long-novel-factory/scripts/novel_ops.py \
  --project-root ./my-novel init --title "新书暂定名" --target-han 500000

# 2) 实时统计分卷与全书纯汉字体量
python3 skills/long-novel-factory/scripts/novel_ops.py \
  --project-root ./my-novel stats

# 3) 自动化连续性终检（扫描 typo_watch 拼写漂移 + FXX/VolXX 元信息泄漏 + 超期未回收伏笔）
python3 skills/long-novel-factory/scripts/novel_ops.py \
  --project-root ./my-novel check-continuity --json

# 4) 零第三方库导出标准排版 TXT + DOCX（宋体小四 1.5 倍行距）
python3 skills/long-novel-factory/scripts/novel_ops.py \
  --project-root ./my-novel pack-book --title "作品定稿"

# 5) 一键剥离 Markdown 符号，导出网文后台纯净上传 TXT（如 Day 1 前 6 章）
python3 skills/long-novel-factory/scripts/novel_ops.py \
  --project-root ./my-novel export-clean-chapters --start 1 --end 6
```

### 2. `render_launch_visuals.py`：零 PIL 商业书封与小红书 3:4 切片渲染

针对文生图模型中文排版易错字、缺笔划的痛点，采用「无字氛围底图 + Headless Chrome HTML/CSS 精准排版 + macOS `sips` 规格裁切」管线：

```bash
# 导出标准 JSON 配置模板
python3 skills/novel-multi-channel-launch/scripts/render_launch_visuals.py --print-sample-config > visuals.json

# 一键渲染 600x800 JPG 书封 + 900x1200 高清书封 + 1080x1440 小红书 3:4 竖版卡片
python3 skills/novel-multi-channel-launch/scripts/render_launch_visuals.py --config visuals.json
```

> 环境要求：Python 3.9+；`render_launch_visuals.py` 依赖本机 Chrome/Chromium（`--headless=new`）与 macOS `sips`（Linux 环境可将 `sips` 替换为 ImageMagick `convert`）。

---

## 核心工程设计亮点

1. **六层防失忆故事圣经**：用 `04_时间线与资产账本.json`（含 `core_numbers`、`typo_watch` 易漂移错别名字典、逐章事实）和 6 列结构化 `05_伏笔埋设与回收账本.md` 把长篇连续性从「靠模型记性」变成「靠机器校验」。
2. **并行写稿 × 串行写回账本**：允许同卷按批次并行起草与精修（推荐搭配 `natural-chinese-prose` 与 `natural-chinese-dialogue`），但账本与伏笔表严格由主控按章序串行更新，杜绝并发覆盖。
3. **2026 平台合规与实盘避坑**：内置 [`platform-playbooks-2026.md`](./skills/novel-multi-channel-launch/references/platform-playbooks-2026.md)，覆盖未确权前限发前 6 章测流、严禁误点独家签约、AI 生成内容如实申报、番茄 Lv.0 未签约前台不可搜实测结论、以及小红书 20 字标题红线与风控扫码停手规范。

---

## License

[MIT](./LICENSE)
