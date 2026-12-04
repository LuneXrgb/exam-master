#!/usr/bin/env python3
"""题库校验器（exam-master）。

用法:
    python3 validate_questions.py <questions.json> [--kp <knowledge-points.json>] [--strict]

校验内容（ERROR 阻断交付，WARN 提示）:
  ERROR  题目 ID 重复/缺失、题型或来源类型不在枚举内、知识点未关联、
         选择题答案不合法、选项文本重复、原题缺出处、解析缺失、
         主观题缺得分点、题干近重复（相似度 >= 0.92）、难度越界、
         变式/AI 题缺参考答案、answer_source 取值非法
  WARN   题干相似度 0.80–0.92、单选答案字母分布偏差（题量>=10 时某字母 >40%）、
         最长选项即正确答案的题目占比 >30%、填空题缺可接受答案列表、
         ID 不符合 Q-### 格式、
         原题未提供参考答案（标记为「资料未提供答案」，不自动打分、不计入正确率）、
         原题答案为 AI 补充（answer_source=ai_supplemented，已标记来源）

判题口径（与交互式复习页 assets/review-template.html 完全一致，见 grade_answer）:
  多选按集合判分（顺序无关、全对才算对）；填空/代码填空的 answer 可为数组
  （多个可接受答案，命中任一即对，比较前去全部空白并转小写）；
  无参考答案的题目不自动打分、不计入正确率分母（grade_answer 返回 None）。

退出码: 0 = 无 ERROR（--strict 时还需无 WARN）; 1 = 校验不通过; 2 = 文件无法解析。
仅使用 Python 3 标准库。
"""
import argparse
import json
import re
import sys
from collections import Counter

QUESTION_TYPES = {
    "single_choice", "multiple_choice", "true_false", "fill_blank",
    "term", "short_answer", "calculation", "comprehensive",
    "code_reading", "code_blank", "algorithm_design",
}
SOURCE_TYPES = {"original", "variant", "ai"}
CHOICE_TYPES = {"single_choice", "multiple_choice", "true_false"}
SUBJECTIVE_TYPES = {
    "term", "short_answer", "calculation", "comprehensive",
    "code_reading", "algorithm_design",
}
ID_RE = re.compile(r"^Q-\d{3,}$")


def normalize(text):
    """归一化题干用于相似度比较：去空白与标点、转小写。"""
    return re.sub(r"[\s\W_]+", "", str(text).lower())


def bigrams(text):
    """字符 bigram 集合：比单字集合更能区分中文题干的实际内容差异。"""
    if len(text) < 2:
        return {text} if text else set()
    return {text[i:i + 2] for i in range(len(text) - 1)}


def jaccard(a, b):
    sa, sb = bigrams(a), bigrams(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


ANSWER_SOURCES = {"provided", "ai_supplemented"}


def has_reference_answer(question):
    """题目是否带有可用于自动判分的参考答案。"""
    a = question.get("answer")
    if a is None:
        return False
    if isinstance(a, str):
        return bool(a.strip())
    if isinstance(a, list):
        return len(a) > 0
    return True


def acceptable_answers(answer):
    """把 answer 归一为可接受答案列表（填空题可为多个可接受答案）。"""
    if isinstance(answer, list):
        return list(answer)
    return [answer]


def normalize_answer_text(text):
    """填空判分规范化：去全部空白、转小写（与复习页 JS 实现一致）。"""
    return re.sub(r"\s+", "", str(text).strip().lower())


def grade_answer(question, user_answer):
    """统一判题（与 assets/review-template.html 的 gradeAnswer 同规则）。

    返回 True/False 表示对错；返回 None 表示不自动打分：
    题目无参考答案（「资料未提供答案」）或主观题（按得分点人工/自评）。
    """
    if not has_reference_answer(question):
        return None
    qtype = question.get("type")
    ref = question.get("answer")
    if qtype == "multiple_choice":
        if not isinstance(ref, list):
            return None
        if isinstance(user_answer, (list, tuple, set)):
            user_set = set(user_answer)
        else:
            user_set = {user_answer}
        return user_set == set(ref)
    if qtype in ("fill_blank", "code_blank"):
        norm = normalize_answer_text(user_answer)
        return any(normalize_answer_text(a) == norm for a in acceptable_answers(ref))
    if qtype in ("single_choice", "true_false") or question.get("options"):
        return str(user_answer) == str(ref)
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="校验 exam-master 题库 JSON")
    parser.add_argument("bank", help="题库 JSON 文件路径")
    parser.add_argument("--kp", help="知识点 JSON 文件路径（校验知识点关联）")
    parser.add_argument("--strict", action="store_true", help="警告也判为不通过")
    args = parser.parse_args(argv)

    errors, warns = [], []

    try:
        bank = load_json(args.bank)
    except (OSError, json.JSONDecodeError) as e:
        print(f"FATAL: 无法读取题库文件: {e}")
        return 2

    questions = bank.get("questions")
    if not isinstance(questions, list) or not questions:
        print("FATAL: 题库缺少非空的 questions 数组")
        return 2

    kp_ids = None
    if args.kp:
        try:
            kp_data = load_json(args.kp)
            kp_ids = {kp.get("id") for kp in kp_data.get("knowledge_points", [])}
        except (OSError, json.JSONDecodeError) as e:
            print(f"FATAL: 无法读取知识点文件: {e}")
            return 2

    seen_ids = {}
    stems = []  # (id, normalized stem)
    single_answers = []
    longest_is_answer = 0
    longest_checkable = 0
    unscored = 0  # 无参考答案、不计入正确率的题目数

    for idx, q in enumerate(questions):
        qid = q.get("id") or f"<第{idx + 1}题,无ID>"
        where = f"[{qid}]"

        # ---- 基础字段 ----
        if not q.get("id"):
            errors.append(f"{where} 缺少 id")
        else:
            if q["id"] in seen_ids:
                errors.append(f"{where} ID 与 {seen_ids[q['id']]} 重复")
            seen_ids[q.get("id")] = qid
            if not ID_RE.match(str(q["id"])):
                warns.append(f"{where} ID 不符合 Q-### 格式")
        if not str(q.get("stem", "")).strip():
            errors.append(f"{where} 题干为空")
        qtype = q.get("type")
        if qtype not in QUESTION_TYPES:
            errors.append(f"{where} 题型不在枚举内: {qtype!r}")
        stype = q.get("source_type")
        if stype not in SOURCE_TYPES:
            errors.append(f"{where} 来源类型不在枚举内: {stype!r}")
        if stype == "original" and not str(q.get("source_ref", "")).strip():
            errors.append(f"{where} 原题缺少 source_ref 出处")
        if stype in ("variant", "ai") and not str(q.get("source_ref", "")).strip():
            warns.append(f"{where} 变式/AI 题建议填写 source_ref（原题出处或知识点来源）")
        diff = q.get("difficulty")
        if diff is not None and (not isinstance(diff, int) or not 1 <= diff <= 5):
            errors.append(f"{where} difficulty 必须是 1–5 的整数，实际为 {diff!r}")
        # ---- 参考答案与答案来源 ----
        no_ref = not has_reference_answer(q)
        if no_ref:
            unscored += 1
            if stype == "original":
                warns.append(
                    f"{where} 原题未提供参考答案（资料未提供答案）：不自动打分、不计入正确率"
                )
            elif qtype in CHOICE_TYPES or qtype in ("fill_blank", "code_blank"):
                errors.append(f"{where} 变式/AI 题缺少参考答案 answer")
        asrc = q.get("answer_source")
        if asrc is not None and asrc not in ANSWER_SOURCES:
            errors.append(
                f"{where} answer_source 不在枚举内: {asrc!r}（应为 provided 或 ai_supplemented）"
            )
        elif asrc == "ai_supplemented":
            warns.append(
                f"{where} 答案为 AI 补充（answer_source=ai_supplemented），交付时须明示来源"
            )
        if not str(q.get("explanation", "")).strip():
            if stype == "original" and no_ref:
                warns.append(f"{where} 原题无参考答案且缺少 explanation（资料未提供答案）")
            else:
                errors.append(f"{where} 缺少 explanation 解析")

        # ---- 知识点关联 ----
        kp_id = q.get("kp_id")
        if not kp_id:
            errors.append(f"{where} 缺少 kp_id，未关联知识点")
        elif kp_ids is not None and kp_id not in kp_ids:
            errors.append(f"{where} 关联的知识点 {kp_id} 不在知识点清单中")

        # ---- 题型相关 ----
        options = q.get("options") or []
        answer = q.get("answer")
        if options and qtype not in CHOICE_TYPES:
            # 带选项的其他题型（如程序阅读题）：做通用选项校验
            keys = [o.get("key") for o in options]
            if len(set(keys)) != len(keys):
                errors.append(f"{where} 选项 key 重复: {keys}")
            texts = [normalize(o.get("text", "")) for o in options]
            if len(set(texts)) != len(texts):
                errors.append(f"{where} 存在文本重复的选项")
            if not no_ref and isinstance(answer, str) and answer not in keys:
                errors.append(f"{where} 答案 {answer!r} 不在选项中 {keys}")
        if qtype in CHOICE_TYPES:
            if len(options) < 2:
                errors.append(f"{where} 选择/判断题选项少于 2 个")
            keys = [o.get("key") for o in options]
            if len(set(keys)) != len(keys):
                errors.append(f"{where} 选项 key 重复: {keys}")
            texts = [normalize(o.get("text", "")) for o in options]
            if len(set(texts)) != len(texts):
                errors.append(f"{where} 存在文本重复的选项")
            for o in options:
                if not str(o.get("why", "")).strip():
                    warns.append(f"{where} 选项 {o.get('key')} 缺少 why（应点名对应误解）")
            if qtype == "single_choice":
                if no_ref:
                    pass  # 原题无参考答案：已在上方警告，不判非法
                elif answer not in keys:
                    errors.append(f"{where} 单选答案 {answer!r} 不在选项中 {keys}")
                else:
                    single_answers.append(answer)
                    # 最长选项偏差统计
                    if options:
                        longest = max(options, key=lambda o: len(str(o.get("text", ""))))
                        longest_checkable += 1
                        if longest.get("key") == answer:
                            longest_is_answer += 1
            elif qtype == "multiple_choice":
                if no_ref:
                    pass
                elif not isinstance(answer, list) or not answer:
                    errors.append(f"{where} 多选答案必须是非空数组")
                elif not set(answer) <= set(keys):
                    errors.append(f"{where} 多选答案 {answer!r} 含非法选项 {keys}")
                elif len(answer) >= len(keys) and len(keys) > 0:
                    warns.append(f"{where} 多选答案包含全部选项，请复核")
            elif qtype == "true_false":
                if len(options) != 2:
                    errors.append(f"{where} 判断题必须恰好 2 个选项（对/错）")
                if not no_ref and answer not in keys:
                    errors.append(f"{where} 判断题答案 {answer!r} 不在选项中 {keys}")
        elif qtype in ("fill_blank", "code_blank"):
            if not no_ref:
                for a in acceptable_answers(answer):
                    if not isinstance(a, str) or not a.strip():
                        errors.append(f"{where} 填空可接受答案必须是非空字符串: {a!r}")
        if qtype in SUBJECTIVE_TYPES and not options:
            pts = q.get("scoring_points")
            if not isinstance(pts, list) or not pts:
                errors.append(f"{where} 主观题缺少 scoring_points 得分点")

        stems.append((qid, normalize(q.get("stem", ""))))

    # ---- 题干近重复 ----
    for i in range(len(stems)):
        for j in range(i + 1, len(stems)):
            sim = jaccard(stems[i][1], stems[j][1])
            if sim >= 0.92:
                errors.append(
                    f"题干近重复: {stems[i][0]} 与 {stems[j][0]} 相似度 {sim:.2f}（疑似马甲题/重复题）"
                )
            elif sim >= 0.80:
                warns.append(
                    f"题干相似度偏高: {stems[i][0]} 与 {stems[j][0]} 相似度 {sim:.2f}，请人工复核"
                )

    # ---- 答案分布 ----
    if len(single_answers) >= 10:
        total = len(single_answers)
        for letter, cnt in Counter(single_answers).most_common():
            if cnt / total > 0.40:
                warns.append(
                    f"单选答案分布偏差: 字母 {letter} 占 {cnt}/{total}（{cnt / total:.0%} > 40%）"
                )
                break
    if longest_checkable >= 10 and longest_is_answer / longest_checkable > 0.30:
        warns.append(
            f"最长选项即答案的题目占 {longest_is_answer}/{longest_checkable}"
            f"（{longest_is_answer / longest_checkable:.0%} > 30%），易被猜题"
        )

    # ---- 输出 ----
    for e in errors:
        print(f"ERROR: {e}")
    for w in warns:
        print(f"WARN:  {w}")
    print(
        f"共 {len(questions)} 题｜ERROR {len(errors)}｜WARN {len(warns)}｜"
        f"单选题 {len(single_answers)}｜无参考答案(不计分) {unscored}"
    )
    if errors or (args.strict and warns):
        print("结论: 不通过")
        return 1
    print("结论: 通过" + ("（有警告，见上）" if warns else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
