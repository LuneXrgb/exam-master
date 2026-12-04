#!/usr/bin/env python3
"""交互式 HTML 复习页构建器（exam-master）。

用法:
    python3 build_review_html.py <course-data.json> -o <review.html> [--template <review-template.html>]

course-data.json 结构:
    {
      "course": "数据结构",
      "exam_scope": "第1-7章",
      "mock_minutes": 30,
      "knowledge_points": [
        {"id": "KP-6-03", "chapter": "第六章 树和二叉树", "name": "线索二叉树",
         "priority": 3, "core": "一句话核心结论", "detail": "详细讲解（纯文本，页面一律转义后渲染，不解析 HTML）",
         "source": "第六章-树.pptx，第23页"}
      ],
      "questions": [ ... 与 scripts/validate_questions.py 相同的题库格式 ... ]
    }

把数据 JSON 注入 assets/review-template.html 的 __STUDY_DATA_JSON__ 占位符，
产出单个自包含 HTML（无外部依赖，离线可用）。仅使用 Python 3 标准库。
"""
import argparse
import json
import os
import sys

PLACEHOLDER = "__STUDY_DATA_JSON__"


def main(argv=None):
    parser = argparse.ArgumentParser(description="构建 exam-master 交互式复习页")
    parser.add_argument("data", help="课程数据 JSON 路径")
    parser.add_argument("-o", "--output", required=True, help="输出 HTML 路径")
    parser.add_argument(
        "--template",
        default=os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "assets", "review-template.html"
        ),
        help="HTML 模板路径（默认使用 skill 自带模板）",
    )
    args = parser.parse_args(argv)

    try:
        with open(args.data, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"FATAL: 无法读取课程数据: {e}")
        return 2

    kps = data.get("knowledge_points")
    questions = data.get("questions")
    if not isinstance(kps, list) or not kps:
        print("FATAL: 课程数据缺少非空的 knowledge_points 数组")
        return 2
    if not isinstance(questions, list):
        print("FATAL: 课程数据缺少 questions 数组")
        return 2
    if not str(data.get("course", "")).strip():
        print("FATAL: 课程数据缺少 course 课程名")
        return 2

    try:
        with open(args.template, "r", encoding="utf-8") as f:
            template = f.read()
    except OSError as e:
        print(f"FATAL: 无法读取模板: {e}")
        return 2
    if PLACEHOLDER not in template:
        print(f"FATAL: 模板中找不到占位符 {PLACEHOLDER}")
        return 2

    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = template.replace(PLACEHOLDER, payload)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)
    print(
        f"已生成 {args.output}｜课程: {data['course']}｜"
        f"知识点 {len(kps)} 个｜题目 {len(questions)} 道｜大小 {len(html.encode('utf-8'))} 字节"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
