# 题库编写模板（与 questions.json 字段一一对应）

出题时逐题按此模板填写，写完运行 `scripts/validate_questions.py` 校验。

## 通用字段

- **id**：`Q-001` 起全局递增，不复用；学生已作答的题不得改题意/答案，修题换新 ID。
- **kp_id**：关联的知识点 ID，必须存在于 knowledge-points.json。
- **type**：single_choice / multiple_choice / true_false / fill_blank / term / short_answer / calculation / comprehensive / code_reading / code_blank / algorithm_design。
- **source_type**：original（原题）/ variant（变式）/ ai（自编）。
- **source_ref**：原题写真实出处（文件+题号）；变式写所改编原题出处；自编写依据的资料出处。
- **difficulty**：1–5 整数（结构难度：步骤数与条件数的下限估计）。
- **stem**：题干。条件充分、无歧义、数值可手算。
- **explanation**：完整解析（见各题型要求）。
- **scoring_points**：主观题必填，按考试给分点逐条写。

## 选择题（single_choice / multiple_choice）

- options 每项含 key / text / why。
- why 写法：正确项写"为什么对（依据定义/公式……）"；错误项必须点名误解，
  例如："把中序前驱误当作后继——线索方向反了"。
- 干扰项来自真实误解，不用"以上都不是"凑数；正确项长度不要明显长于其他项。
- answer：单选为 key 字符串；多选为 key 数组。

## 判断题（true_false）

- options 固定两项：{"key":"A","text":"对"}、{"key":"B","text":"错"}（why 分别说明）。
- 假命题的造法：把真命题改动一个关键限定词（范围、条件、方向），并在 why 中指出改动点。

## 填空题（fill_blank）

- answer 可为字符串，或可接受答案数组（同义/等值写法都列上，如 ["0.5", "1/2", "50%"]）。
- 题干中以 `____` 标出空位；多空时在 explanation 中逐空说明。

## 主观题（term / short_answer / calculation / comprehensive / code_reading / algorithm_design）

- explanation 给可直接书写的标准答案全文；calculation/algorithm 必须分步，
  第一步写原始定义或通用公式，禁止只给最终结果。
- scoring_points 按阅卷口径拆分，如 ["写出起始公式（2分）", "列式正确（3分）", "结果与单位（2分）"]，
  分值可按课程习惯调整，无分值信息时只写得分点不写分值。
