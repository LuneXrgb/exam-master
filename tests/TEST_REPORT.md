# 测试报告 — exam-master（2026-12-04 修订版）

- 测试日期：2026-12-04
- 环境：Python 3.12.3、Node v24.22.1 + jsdom（临时安装于 /tmp/em-node-test，不随仓库分发）、LibreOffice（验收讲义渲染）
- 结论：**Python 测试 18/18 通过（原 12 项全部保留并通过 + 新增 6 项）；网页回归测试 26 项断言全部通过；
  Codex 官方校验器实测通过（见 VALIDATION.md）；验收讲义/题库达标（见交付目录 acceptance/ACCEPTANCE.md）。**

## 一、Python 测试（python3 -m unittest discover -s tests）

原有 12 项（全部保留，未改动断言）：

| # | 测试 | 结果 |
|---|---|---|
| 1 | TestValidateQuestions.test_demo_bank_passes | 通过 |
| 2 | TestValidateQuestions.test_demo_bank_source_types_present | 通过 |
| 3 | TestValidateQuestions.test_invalid_bank_fails_with_specific_errors | 通过 |
| 4 | TestValidateQuestions.test_answer_distribution_bias_warns | 通过 |
| 5 | TestValidateQuestions.test_missing_file_is_fatal | 通过 |
| 6 | TestValidateProgress.test_demo_state_passes_and_summarizes | 通过 |
| 7 | TestValidateProgress.test_invalid_state_fails | 通过 |
| 8 | TestValidateProgress.test_progress_export_import_roundtrip | 通过 |
| 9 | TestBuildHtml.test_build_demo_review_page | 通过 |
| 10 | TestSkillStructure.test_required_files_exist | 通过 |
| 11 | TestSkillStructure.test_skill_frontmatter | 通过 |
| 12 | TestSkillStructure.test_no_fake_exam_frequency_rule | 通过 |

新增 6 项（TestUnifiedGrading，统一判题口径）：

| # | 测试 | 结果 |
|---|---|---|
| 13 | test_multiple_choice_set_semantics（多选乱序判对、少选/多选判错） | 通过 |
| 14 | test_fill_blank_multiple_acceptable_answers（多可接受答案命中任一、空白/大小写规范化、代码填空） | 通过 |
| 15 | test_original_without_answer_is_unscored（无答案原题 grade 返回 None、主观题不自动打分） | 通过 |
| 16 | test_original_without_answer_warns_not_errors（校验器只警告且统计「不计分 1」） | 通过 |
| 17 | test_ai_question_without_answer_errors（AI 题缺答案仍报错） | 通过 |
| 18 | test_ai_supplemented_answer_must_be_marked（ai_supplemented 有标记只警告；非法标记值报错） | 通过 |

运行输出：`Ran 18 tests in 0.64s — OK`

## 二、网页回归测试（node tests/test_review_page.js，jsdom 驱动真实页面）

执行方式：脚本自备测试课程数据（5 题：单选×2、多选、填空多答案、无答案原题），
经 `scripts/build_review_html.py` 生成真实复习页后载入 jsdom，通过 DOM 点击与页面
`__EM_TEST__` 钩子驱动。共 26 项断言，全部通过，输出摘要：

- 场景 A 统一判题（9 项）：单选答对；多选 [C,A] 乱序判对（集合判分）；填空命中第二个
  可接受答案且去空白规范化；无答案原题作答后 correct=null、不产生错题、正确率分母不含它（3/3=100%）；
  知识点 detail 按纯文本转义渲染（`<b>` 未被解析为标签）。
- 场景 B 模考分离（9 项）：模考创建独立 attempt（5 题）；模考中答 Q-002 后页面无解析文本、
  选项无对错 class、练习记录无 Q-002、答案只存入本场 attempt；交卷后 attempt.score =
  {scored:1, correct:1}（只计本场），练习记录 Q-001 完好、未被覆盖；成绩单生成。
- 场景 C 导入校验（8 项）：正常导出→导入恢复成功；异课程文件被拒（「课程不一致」）且
  localStorage 原进度未变；mistakes 写成对象被拒；引用不存在题目 ID 被拒；模拟刷新
  （新 jsdom 窗口 + 同一 localStorage 快照）后练习进度与模考记录仍在、页面正常渲染。

注：导入走页面暴露的 `importData()` 逻辑入口（与文件选择框同一函数），FileReader 读文件
的薄封装层未在 jsdom 中单独驱动。

## 三、Skill 安装校验（官方校验器）

Codex 官方 skill-creator `quick_validate.py`（openai/skills 仓库）实测：
修订后输出 `Skill is valid!`；修订前对照副本输出
`Unexpected key(s) in SKILL.md frontmatter: author, compatibility, version...`。
命令与输出原文存档于 `tests/VALIDATION.md`。

## 四、示例与验收命令复跑

```bash
python3 scripts/validate_questions.py examples/demo-course/questions.json \
    --kp examples/demo-course/knowledge-points.json
# 共 8 题｜ERROR 0｜WARN 0｜单选题 3｜无参考答案(不计分) 0 — 结论: 通过

python3 scripts/validate_progress.py examples/demo-course/study-state.json \
    --questions examples/demo-course/questions.json
# 首次正确率 4/6 = 67%｜错题 open 1 条 — 结论: 通过
```

验收（中序线索二叉树素材 → 一页 Word 讲义 + 3 道题）：产物与核对结果见交付目录
`acceptance/ACCEPTANCE.md`；讲义经 LibreOffice 转 PDF 实测恰好 1 页，题库校验 ERROR 0。

## 未验证项（明确声明）

- **ChatGPT 的 ZIP 上传安装：未验证**（仅完成 Codex 官方校验器校验，未在 ChatGPT 端实际上传）。
- 讲义在 Microsoft Word 本体中的打开效果未验证（以 python-docx 回读 + LibreOffice 渲染替代）。
- 复习页在真实浏览器（非 jsdom）中的点击交互未验证；jsdom 回归已覆盖页面逻辑层。
- 其他学科的完整示例仍只有数据结构一科（与上一版相同，未变化）。
