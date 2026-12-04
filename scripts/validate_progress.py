#!/usr/bin/env python3
"""学习进度校验器（exam-master）。

用法:
    python3 validate_progress.py <study-state.json> [--questions <questions.json>]

校验 study-state.json 的结构与枚举合法性，并输出掌握情况汇总
（知识点状态分布、首次正确率、未解决错题数）。掌握口径按首次作答统计，
本脚本只校验状态文件内部一致性，不改写任何数据。

退出码: 0 = 通过; 1 = 校验不通过; 2 = 文件无法解析。
仅使用 Python 3 标准库。
"""
import argparse
import json
import sys
from collections import Counter

KP_STATUSES = {"unseen", "learning", "mastered", "weak"}
ERROR_TYPES = {"concept", "formula", "condition", "calculation", "reading", "step", "other"}
MISTAKE_STATUSES = {"open", "fixed"}
MODES = {"cram", "focused", "systematic", "drill", "mock"}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    parser = argparse.ArgumentParser(description="校验 exam-master 学习进度 JSON")
    parser.add_argument("state", help="study-state.json 路径")
    parser.add_argument("--questions", help="题库 JSON 路径（校验错题题目引用）")
    args = parser.parse_args(argv)

    errors, warns = [], []
    try:
        state = load_json(args.state)
    except (OSError, json.JSONDecodeError) as e:
        print(f"FATAL: 无法读取进度文件: {e}")
        return 2

    if state.get("version") != 1:
        errors.append(f"version 必须为 1，实际为 {state.get('version')!r}")
    if not str(state.get("course", "")).strip():
        errors.append("缺少 course 课程名")
    mode = state.get("mode")
    if mode is not None and mode not in MODES:
        errors.append(f"mode 不在枚举内: {mode!r}（应为 {sorted(MODES)} 之一）")
    if not state.get("updated_at"):
        warns.append("缺少 updated_at，恢复进度时无法判断新旧")

    kp_map = state.get("knowledge_points")
    if kp_map is None:
        kp_map = {}
    if not isinstance(kp_map, dict):
        errors.append("knowledge_points 必须是对象（知识点ID -> 状态）")
        kp_map = {}

    total_attempts = 0
    total_correct = 0
    for kp_id, rec in kp_map.items():
        if not isinstance(rec, dict):
            errors.append(f"[{kp_id}] 状态记录必须是对象")
            continue
        st = rec.get("status")
        if st not in KP_STATUSES:
            errors.append(f"[{kp_id}] status 不在枚举内: {st!r}")
        att, cor = rec.get("attempts", 0), rec.get("correct", 0)
        if not isinstance(att, int) or not isinstance(cor, int) or att < 0 or cor < 0:
            errors.append(f"[{kp_id}] attempts/correct 必须是非负整数")
        elif cor > att:
            errors.append(f"[{kp_id}] correct({cor}) 大于 attempts({att})，数据不一致")
        else:
            total_attempts += att
            total_correct += cor
        if rec.get("last_result") not in (None, "right", "wrong", "skip"):
            warns.append(f"[{kp_id}] last_result 取值异常: {rec.get('last_result')!r}")

    question_ids = None
    if args.questions:
        try:
            bank = load_json(args.questions)
            question_ids = {q.get("id") for q in bank.get("questions", [])}
        except (OSError, json.JSONDecodeError) as e:
            print(f"FATAL: 无法读取题库文件: {e}")
            return 2

    mistakes = state.get("mistakes") or []
    if not isinstance(mistakes, list):
        errors.append("mistakes 必须是数组")
        mistakes = []
    open_count = 0
    for i, m in enumerate(mistakes):
        where = f"[错题#{i + 1} {m.get('question_id', '?')}]"
        if not m.get("question_id"):
            errors.append(f"{where} 缺少 question_id")
        elif question_ids is not None and m["question_id"] not in question_ids:
            errors.append(f"{where} 引用的题目不在题库中")
        if not m.get("kp_id"):
            errors.append(f"{where} 缺少 kp_id")
        elif kp_map and m["kp_id"] not in kp_map:
            warns.append(f"{where} 知识点 {m['kp_id']} 未出现在 knowledge_points 状态中")
        if m.get("error_type") not in ERROR_TYPES:
            errors.append(f"{where} error_type 不在枚举内: {m.get('error_type')!r}")
        if m.get("status") not in MISTAKE_STATUSES:
            errors.append(f"{where} status 不在枚举内: {m.get('status')!r}")
        elif m["status"] == "open":
            open_count += 1
        if "user_answer" not in m or "correct_answer" not in m:
            warns.append(f"{where} 建议记录 user_answer 与 correct_answer 以便复盘")

    # ---- 汇总输出 ----
    status_dist = Counter(
        rec.get("status") for rec in kp_map.values() if isinstance(rec, dict)
    )
    for e in errors:
        print(f"ERROR: {e}")
    for w in warns:
        print(f"WARN:  {w}")
    print(f"课程: {state.get('course')}｜模式: {state.get('mode')}")
    print(
        "知识点状态: "
        + "，".join(f"{k}={status_dist.get(k, 0)}" for k in sorted(KP_STATUSES))
        + f"（共 {len(kp_map)} 个已登记）"
    )
    if total_attempts:
        print(f"练习首次正确率: {total_correct}/{total_attempts} = {total_correct / total_attempts:.0%}")
    else:
        print("练习首次正确率: 暂无作答记录")
    print(f"错题: 共 {len(mistakes)} 条，未解决(open) {open_count} 条")
    if errors:
        print("结论: 不通过")
        return 1
    print("结论: 通过" + ("（有警告，见上）" if warns else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
