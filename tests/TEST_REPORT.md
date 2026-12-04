# 测试报告 — exam-master（2026-12-04 修订版）

- 测试日期：2026-12-04
- 环境：Python 3.12.3、Node v24.22.1 + jsdom（临时安装于 /tmp/em-node-test，不随仓库分发）、LibreOffice（验收讲义渲染）
- 结论：**Python 测试 18/18 通过（原 12 项全部保留并通过 + 新增 6 项）；网页回归测试 26 项断言全部通过；
  Codex 官方校验器实测通过（见 VALIDATION.md）；验收讲义/题库达标（见交付目录 acceptance/ACCEPTANCE.md）。**
- 第二轮修订（PR #1 审查反馈 3 项）已追加：网页回归断言增至 **46 项，全部通过**，见文末第五节。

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

## 五、第二轮修订回归（PR #1 审查反馈，2026-12-04）

针对 PR #1 独立审查复现的 3 个问题修复，改动文件仅 `assets/review-template.html`
与本测试文件。新增回归断言 20 项（T1×6、T2a×4、T2b×6、T3×4），先在未修复模板上
运行复现（15 项失败），修复后 **46 项断言全部通过**；Python 测试仍 18/18 通过；
示例题库/进度校验复跑仍 ERROR 0、结论通过。

- **T1 模考填空丢答案（含练习区核查）**：模考填空改为 input 事件即自动保存到
  本场作答；交卷/超时前再收割输入框最新值兜底。测试真实执行：输入「二叉链表」
  → 不点保存、点击下一题选项触发整页重渲染 → 切回断言输入框与 attempt.answers
  中答案仍在 → 交卷断言计分 2 题、填空判对、成绩单显示「Q-004：✅ 对」。
  练习区核查结论：**同样受影响**——练习填空未点「判分」时，点击其他题选项会
  触发整页重渲染，未判分输入同样被冲掉；已用 pendingFill 暂存 + 渲染恢复同口径
  修复，测试断言覆盖。
- **T2a 残缺 mockAttempts 导入**：导入校验补全每场模考的结构校验（id、startedAt、
  endsAt、questionIds 非空且题目存在、answers 为对象且引用合法、submitted 布尔、
  submittedAt/score 结构、已交卷须有 score），全部通过才一次性写入。测试：只含
  id 的记录、缺 answers 的记录均被整体拒绝并指明 mockAttempts，两次拒绝后
  localStorage 与导入前逐字一致、页面正常渲染（修复前是先写存储、渲染时才抛错）。
- **T2b 导入进行中模考恢复界面**：导入成功后若存在未交卷模考，立即停旧计时并
  按 endsAt 剩余时间重启倒计时、显示交卷按钮。测试：窗口 A 开考答 1 题→导出→
  空白窗口 B 导入→断言倒计时显示「剩余」、交卷按钮可见、作答恢复→继续答题并
  正常交卷（本场 2 题全对）。
- **T3 无答案题导出统计口径**：`buildExportData()` 与网页判分（renderStats）统一
  口径——correct===null 的作答不计入 attempts/correct，单独记 `unscored`，
  last_result 只取可计分作答，知识点 status 不再被无答案题拖成 weak。测试：只答
  一道无答案原题后导出，断言该知识点 attempts=0、correct=0、unscored=1、status 非 weak。
  `scripts/validate_progress.py` 核查结论：它只消费进度文件中已存的 attempts/correct
  做汇总、不从逐题作答另行重算，无独立口径需改；导出端修正后其汇总自动一致，
  本轮未改该脚本。示例 study-state.json 不含无答案题作答，不受影响。
