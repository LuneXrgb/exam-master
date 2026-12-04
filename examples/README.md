# 示例：数据结构迷你课程（demo-course）

一套可直接跑通全流程的虚构示例，用来验证 Skill 的数据契约与脚本。

| 文件 | 说明 |
|---|---|
| materials.md | 模拟的原始资料摘录（课件 + 一份期末试卷），带演示页码 |
| knowledge-points.json | 知识点注册表：4 个知识点，含来源、星级与证据标记 |
| questions.json | 题库：8 题，含原题 2、变式 1、AI 自编 5，覆盖单选/判断/填空/程序阅读/算法设计/简答 |
| course-data.json | 构建交互式复习页的课程数据（由上面两份文件组装） |
| study-state.json | 示例学习进度：含 1 条未解决错题与各知识点掌握状态 |

快速验证（在 skill 根目录执行）：

```bash
python3 scripts/validate_questions.py examples/demo-course/questions.json --kp examples/demo-course/knowledge-points.json
python3 scripts/validate_progress.py examples/demo-course/study-state.json --questions examples/demo-course/questions.json
python3 scripts/build_review_html.py examples/demo-course/course-data.json -o /tmp/review.html
python3 -m unittest discover -s tests
```
