# 测试报告 — exam-master v1.0.0

- 测试日期：2026-12-04
- 环境：Python 3.12.3（脚本与测试仅用标准库）、Node（仅用于 HTML 模板 JS 语法检查）
- 结论：**自动化测试 12/12 通过**；12 项验收场景中 4 项已验证、5 项部分验证、2 项未验证、1 项文档级通过（明细见 scenarios.md）。未验证项不宣称通过。

## 实际运行的命令与结果

```bash
# 1. 单元/集成测试全套
python3 -m unittest discover -s tests
# Ran 12 tests in 0.46s — OK

# 2. 示例题库校验（带知识点关联）
python3 scripts/validate_questions.py examples/demo-course/questions.json \
    --kp examples/demo-course/knowledge-points.json
# 共 8 题｜ERROR 0｜WARN 0｜单选题 3 — 结论: 通过

# 3. 示例进度校验
python3 scripts/validate_progress.py examples/demo-course/study-state.json \
    --questions examples/demo-course/questions.json
# 知识点状态: learning=2, mastered=1, weak=1｜首次正确率 4/6 = 67%｜错题 open 1 条 — 结论: 通过

# 4. 示例复习页构建
python3 scripts/build_review_html.py examples/demo-course/course-data.json -o review.html
# 已生成｜知识点 4 个｜题目 8 道｜28,732 字节

# 5. 生成页 JS 语法检查
node --check <提取的引擎脚本>
# JS syntax OK
```

## 测试过程中发现并修复的问题

1. **题干相似度误判**：初版用单字集合 Jaccard，中文题干因常用字重合被大量误报近重复。
   已改为字符 bigram Jaccard，并为分布偏差测试换用真实异质题干。修复后示例题库 0 警告、负例仍能命中真重复。
2. **带选项的程序阅读题被误判缺得分点**：校验器初版对所有主观题型强制 scoring_points，
   与 code_reading 的选择题形态冲突。已改为：带 options 的题走选项校验，无 options 的主观题才强制得分点。

## 未验证项（明确声明）

- Word/PDF 的实际排版与公式渲染（依赖宿主文档生成能力，本次环境未生成 .docx 实测）。
- 操作系统等其他学科的完整示例（规范已覆盖，未逐科做示例）。
- HTML 复习页的浏览器端到端交互（已做静态检查与 JS 语法检查，未在真实浏览器中点击测试）。
- 单份/多份真实 PPT、PDF 的端到端讲义生成（依赖宿主模型执行 Skill 工作流）。
