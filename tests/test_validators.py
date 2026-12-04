#!/usr/bin/env python3
"""exam-master 脚本与结构测试（unittest，仅标准库）。

运行: python3 -m unittest discover -s tests -v   （在 skill 根目录）
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
DEMO = os.path.join(ROOT, "examples", "demo-course")
FIXTURES = os.path.join(ROOT, "tests", "fixtures")


def run_script(script, *args):
    return subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, script), *args],
        capture_output=True, text=True, cwd=ROOT,
    )


class TestValidateQuestions(unittest.TestCase):
    def test_demo_bank_passes(self):
        r = run_script(
            "validate_questions.py",
            os.path.join(DEMO, "questions.json"),
            "--kp", os.path.join(DEMO, "knowledge-points.json"),
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ERROR 0", r.stdout)

    def test_demo_bank_source_types_present(self):
        """场景7: 原题/变式/自编三种来源在示例题库中都被正确标记。"""
        with open(os.path.join(DEMO, "questions.json"), encoding="utf-8") as f:
            bank = json.load(f)
        types = {q["source_type"] for q in bank["questions"]}
        self.assertEqual(types, {"original", "variant", "ai"})
        for q in bank["questions"]:
            self.assertTrue(q["source_ref"], q["id"])

    def test_invalid_bank_fails_with_specific_errors(self):
        r = run_script(
            "validate_questions.py",
            os.path.join(FIXTURES, "invalid-questions.json"),
            "--kp", os.path.join(DEMO, "knowledge-points.json"),
        )
        self.assertEqual(r.returncode, 1, r.stdout)
        out = r.stdout
        self.assertIn("ID 与", out)               # 重复 ID
        self.assertIn("原题缺少 source_ref", out)  # 原题缺出处
        self.assertIn("不在知识点清单中", out)      # KP-9-99 不存在
        self.assertIn("文本重复的选项", out)        # 选项重复
        self.assertIn("不在选项中", out)           # 答案 Z 非法
        self.assertIn("缺少 scoring_points", out)  # 主观题缺得分点
        self.assertIn("近重复", out)               # 两题题干完全一致

    def test_answer_distribution_bias_warns(self):
        """题库质检: 10 道单选答案全为 A 时应给出分布偏差警告。"""
        topics = [
            "线索二叉树中后继结点的查找规则是什么",
            "栈在表达式求值过程中承担什么作用",
            "图的深度优先遍历需要借助哪种数据结构",
            "哈希表处理冲突的开放定址法如何探测",
            "快速排序一趟划分后基准元素位于何处",
            "二叉排序树删除叶子结点的处理方式",
            "关键路径中活动的最迟开始时间怎样计算",
            "循环队列判断队满需要预留一个存储单元",
            "KMP 算法中 next 数组的含义应当如何理解",
            "折半查找对存储结构有哪些基本要求",
        ]
        qs = []
        for i, topic in enumerate(topics, start=1):
            qs.append({
                "id": f"Q-{i:03d}", "kp_id": "KP-6-03", "type": "single_choice",
                "source_type": "ai", "source_ref": "依据：课件", "difficulty": 2,
                "stem": topic,
                "options": [
                    {"key": "A", "text": f"正确表述 {i}", "why": "对"},
                    {"key": "B", "text": f"错误表述甲 {i}", "why": "错"},
                    {"key": "C", "text": f"错误表述乙 {i}", "why": "错"},
                    {"key": "D", "text": f"错误表述丙 {i}", "why": "错"},
                ],
                "answer": "A", "explanation": "解析。",
            })
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump({"course": "t", "version": 1, "questions": qs}, f, ensure_ascii=False)
            path = f.name
        try:
            r = run_script("validate_questions.py", path)
            self.assertEqual(r.returncode, 0, r.stdout)  # 警告不阻断（非 strict）
            self.assertIn("答案分布偏差", r.stdout)
            r2 = run_script("validate_questions.py", path, "--strict")
            self.assertEqual(r2.returncode, 1, r2.stdout)  # strict 时警告判失败
        finally:
            os.unlink(path)

    def test_missing_file_is_fatal(self):
        r = run_script("validate_questions.py", "/nonexistent/bank.json")
        self.assertEqual(r.returncode, 2)


class TestValidateProgress(unittest.TestCase):
    def test_demo_state_passes_and_summarizes(self):
        """场景11: 进度文件可校验，并能汇总首次正确率与错题数。"""
        r = run_script(
            "validate_progress.py",
            os.path.join(DEMO, "study-state.json"),
            "--questions", os.path.join(DEMO, "questions.json"),
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("首次正确率: 4/6", r.stdout)
        self.assertIn("未解决(open) 1 条", r.stdout)

    def test_invalid_state_fails(self):
        r = run_script(
            "validate_progress.py",
            os.path.join(FIXTURES, "invalid-progress.json"),
            "--questions", os.path.join(DEMO, "questions.json"),
        )
        self.assertEqual(r.returncode, 1, r.stdout)
        out = r.stdout
        self.assertIn("version 必须为 1", out)
        self.assertIn("status 不在枚举内", out)
        self.assertIn("大于 attempts", out)
        self.assertIn("error_type 不在枚举内", out)
        self.assertIn("引用的题目不在题库中", out)

    def test_progress_export_import_roundtrip(self):
        """场景11: HTML 页导出的 study-state 结构可被进度校验器接受（恢复路径）。"""
        state = {
            "version": 1, "course": "数据结构", "mode": "focused",
            "updated_at": "2026-12-04T21:00:00+08:00",
            "knowledge_points": {
                "KP-6-03": {"status": "weak", "attempts": 2, "correct": 0, "last_result": "wrong"}
            },
            "mistakes": [{
                "question_id": "Q-001", "kp_id": "KP-6-03", "user_answer": "B",
                "correct_answer": "A", "error_type": "concept", "status": "open",
                "history": [{"at": "2026-12-04", "result": "wrong"}],
            }],
            "sessions": [],
        }
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(state, f, ensure_ascii=False)
            path = f.name
        try:
            r = run_script(
                "validate_progress.py", path,
                "--questions", os.path.join(DEMO, "questions.json"),
            )
            self.assertEqual(r.returncode, 0, r.stdout)
        finally:
            os.unlink(path)


class TestBuildHtml(unittest.TestCase):
    def test_build_demo_review_page(self):
        """场景(HTML): 示例课程可构建为单文件离线复习页且关键功能齐全。"""
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "review.html")
            r = run_script(
                "build_review_html.py",
                os.path.join(DEMO, "course-data.json"), "-o", out,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(out, encoding="utf-8") as f:
                html = f.read()
            self.assertNotIn("__STUDY_DATA_JSON__", html)      # 占位符已注入
            self.assertIn("数据结构", html)
            self.assertIn("KP-6-03", html)
            self.assertIn("localStorage", html)                # 本地进度保存
            self.assertIn("导入进度", html)                    # 页面端进度导入
            self.assertIn("searchBox", html)                   # 知识点搜索
            self.assertIn("data-theme", html)                  # 深/浅色
            self.assertIn("mockStart", html)                   # 模拟考试入口
            self.assertNotIn("https://", html)                 # 无外部依赖（离线）
            self.assertNotIn("http://", html)


class TestSkillStructure(unittest.TestCase):
    def test_required_files_exist(self):
        required = [
            "SKILL.md", "LICENSE", "NOTICE", "agents/openai.yaml",
            "references/workflow.md", "references/source-grounding.md",
            "references/exam-priority.md", "references/question-generation.md",
            "references/subject-adaptation.md", "references/study-modes.md",
            "references/output-format.md", "references/quality-check.md",
            "scripts/validate_questions.py", "scripts/validate_progress.py",
            "scripts/build_review_html.py",
            "assets/review-template.md", "assets/question-template.md",
            "assets/review-template.html",
        ]
        for rel in required:
            self.assertTrue(os.path.isfile(os.path.join(ROOT, rel)), f"缺少文件: {rel}")

    def test_skill_frontmatter(self):
        with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertTrue(text.startswith("---\n"))
        fm = text.split("---", 2)[1]
        self.assertIn("name: exam-master", fm)
        self.assertIn("description:", fm)

    def test_no_fake_exam_frequency_rule(self):
        """场景6: 规范文件中必须包含无历年试卷时禁止编造考频的硬规则。"""
        with open(os.path.join(ROOT, "references", "exam-priority.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("不得出现考频", text)
        with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as f:
            self.assertIn("不编造考频", f.read())


def _load_validator_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "validate_questions", os.path.join(SCRIPTS, "validate_questions.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write_bank(questions):
    f = tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8"
    )
    json.dump({"course": "t", "version": 1, "questions": questions}, f, ensure_ascii=False)
    f.close()
    return f.name


def _choice_q(qid, **kw):
    q = {
        "id": qid, "kp_id": "KP-6-03", "type": "single_choice",
        "source_type": "ai", "source_ref": "依据：课件", "difficulty": 2,
        "stem": f"题干 {qid} 的内容用于判题规则测试",
        "options": [
            {"key": "A", "text": "选项甲", "why": "对"},
            {"key": "B", "text": "选项乙", "why": "错"},
        ],
        "answer": "A", "explanation": "解析。",
    }
    q.update(kw)
    return q


class TestUnifiedGrading(unittest.TestCase):
    """统一判题口径（与复习页 gradeAnswer 同规则）。"""

    @classmethod
    def setUpClass(cls):
        cls.vq = _load_validator_module()

    def test_multiple_choice_set_semantics(self):
        q = {"type": "multiple_choice", "answer": ["A", "C"]}
        self.assertTrue(self.vq.grade_answer(q, ["C", "A"]))   # 顺序无关
        self.assertTrue(self.vq.grade_answer(q, ["A", "C"]))
        self.assertFalse(self.vq.grade_answer(q, ["A"]))       # 少选不对
        self.assertFalse(self.vq.grade_answer(q, ["A", "B", "C"]))  # 多选不对

    def test_fill_blank_multiple_acceptable_answers(self):
        q = {"type": "fill_blank", "answer": ["二叉树", "二叉链表"]}
        self.assertTrue(self.vq.grade_answer(q, "二叉链表"))    # 命中任一即可
        self.assertTrue(self.vq.grade_answer(q, " 二叉树 "))    # 去空白后命中
        self.assertFalse(self.vq.grade_answer(q, "链表"))
        q2 = {"type": "code_blank", "answer": ["pre = p", "pre=p"]}
        self.assertTrue(self.vq.grade_answer(q2, "PRE=P"))     # 大小写/空白规范化
        q3 = {"type": "fill_blank", "answer": "DEBFCA"}
        self.assertTrue(self.vq.grade_answer(q3, "debfca"))

    def test_original_without_answer_is_unscored(self):
        q = {"type": "single_choice", "source_type": "original", "answer": None}
        self.assertFalse(self.vq.has_reference_answer(q))
        self.assertIsNone(self.vq.grade_answer(q, "A"))        # 不自动打分
        q2 = {"type": "short_answer", "answer": "见解析"}
        self.assertIsNone(self.vq.grade_answer(q2, "任意作答"))  # 主观题不自动打分

    def test_original_without_answer_warns_not_errors(self):
        q = _choice_q("Q-101", source_type="original",
                      source_ref="2025年期末试卷，第3题")
        del q["answer"]
        del q["explanation"]  # 资料未提供答案时解析也可缺失
        path = _write_bank([q])
        try:
            r = run_script("validate_questions.py", path)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("资料未提供答案", r.stdout)
            self.assertIn("不计分) 1", r.stdout)
        finally:
            os.unlink(path)

    def test_ai_question_without_answer_errors(self):
        q = _choice_q("Q-102", source_type="ai")
        del q["answer"]
        path = _write_bank([q])
        try:
            r = run_script("validate_questions.py", path)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("缺少参考答案", r.stdout)
        finally:
            os.unlink(path)

    def test_ai_supplemented_answer_must_be_marked(self):
        q = _choice_q("Q-103", source_type="original",
                      source_ref="2025年期末试卷，第5题",
                      answer_source="ai_supplemented")
        path = _write_bank([q])
        try:
            r = run_script("validate_questions.py", path)
            self.assertEqual(r.returncode, 0, r.stdout)  # 有标记：只警告提示
            self.assertIn("AI 补充", r.stdout)
        finally:
            os.unlink(path)
        q2 = _choice_q("Q-104", answer_source="made_up")
        path = _write_bank([q2])
        try:
            r = run_script("validate_questions.py", path)
            self.assertEqual(r.returncode, 1, r.stdout)  # 非法标记值报错
            self.assertIn("answer_source 不在枚举内", r.stdout)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
