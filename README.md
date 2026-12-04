# 考试速成助手（Exam Master）

一个符合 Agent Skills 规范的通用考试复习 Skill：上传教材、PPT、PDF、讲义、课后习题或历年试卷后，
AI 按「资料解析 → 知识点建库 → 考点分级 → 精编讲义 → 出题/刷题/错题强化 → 模拟考试」的流程，
生成**带出处溯源**的复习资料，帮助大学生在有限时间内高效备考。

## 核心特点

- **考试导向**：知识点按证据分级（★★★/★★/★），无历年试卷时绝不编造考频。
- **防幻觉溯源**：🟢 资料原文（带文件+页码出处）/ 🟡 AI 补充 / 🔴 AI 推测，三级标记贯穿全程。
- **例题驱动**：每个核心知识点配典型例题，从原始定义/通用公式出发分步推导。
- **题库分源标记**：原题 / 变式题 / AI 自编题严格分开；选择题逐选项解析，错误选项对应真实误解。
- **错题闭环**：错因分类 → 先补讲解 → 同原理、不同题面的强化题；掌握度按首次作答统计。
- **五种模式**：极速突击 / 重点复习（默认）/ 系统复习 / 刷题训练 / 模拟考试。
- **进度可携带**：`study-state.json` 统一状态契约，支持跨会话导出/恢复。
- **可选交互式复习页**：单文件离线 HTML，含搜索、星级筛选、自动判分、错题本、模考倒计时、深浅色与进度导入导出。

## 安装

- ChatGPT Skills：把本仓库打包为 zip（顶层为包含 `SKILL.md` 的文件夹）后上传。
- Codex / 其他 Agent Skills 环境：将本文件夹放入约定的 skills 目录。
- 无付费 API 依赖；脚本仅用 Python 3 标准库，无 Python 时可按 SKILL.md 的降级路径人工执行。

## 快速体验

`examples/demo-course/` 是一套数据结构迷你课程示例（4 个知识点、8 道题）：

```bash
python3 scripts/validate_questions.py examples/demo-course/questions.json --kp examples/demo-course/knowledge-points.json
python3 scripts/validate_progress.py examples/demo-course/study-state.json --questions examples/demo-course/questions.json
python3 scripts/build_review_html.py examples/demo-course/course-data.json -o review.html
python3 -m unittest discover -s tests   # 12 项测试
```

## 目录

- `SKILL.md` — 核心指令（铁律、工作流、五种模式、降级原则）
- `references/` — 按需加载的规范：工作流、溯源防幻觉、考点优先级、出题、学科适配、复习模式、输出排版、质检清单
- `scripts/` — 确定性工具：题库校验、进度校验、HTML 构建（纯标准库）
- `assets/` — 讲义模板、题库模板、交互式复习页模板
- `examples/` — 示例课程；`tests/` — 自动化测试与测试报告

## 致谢与许可

设计借鉴了 [universal-examprep-skill](https://github.com/ZeKaiNie/universal-examprep-skill)（ZeKaiNie）与
[study-guide](https://github.com/rzhang569/study-guide)（Ruoshi Zhang）的教学机制与题库审计规则，
详见仓库内 `NOTICE`。本项目以 MIT 许可证发布，见 `LICENSE`。
