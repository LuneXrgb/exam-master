#!/usr/bin/env node
/* exam-master 复习页回归测试（Node + jsdom 驱动真实页面逻辑）。
 *
 * 覆盖场景：
 *  A. 统一判题：多选集合判分（乱序全对才对）、填空多可接受答案命中任一、
 *     原题无参考答案作答后 correct=null（不计分、不进正确率分母）。
 *  B. 模考与练习分离：练习先答 1 题 → 开模考 → 模考中答题不显示答案/解析、
 *     不写练习记录 → 交卷只计本场分数、练习记录不被覆盖。
 *  C. 导入先校验再保存：正常导出→导入可恢复；异课程文件被拒；mistakes 写成
 *     对象被拒；两次失败后模拟刷新（新窗口 + 同一 localStorage 快照），
 *     原进度仍在且页面正常渲染。
 *
 * 运行：
 *   node tests/test_review_page.js
 * 依赖 jsdom：优先 require("jsdom")，否则依次尝试环境变量 EM_JSDOM_PATH 与
 * /tmp/em-node-test/node_modules/jsdom（测试机临时安装位置，不随仓库分发）。
 */
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

let JSDOM;
try { ({ JSDOM } = require("jsdom")); }
catch (e) {
  const candidates = [process.env.EM_JSDOM_PATH, "/tmp/em-node-test/node_modules/jsdom"].filter(Boolean);
  let ok = false;
  for (const c of candidates) { try { ({ JSDOM } = require(c)); ok = true; break; } catch (_) {} }
  if (!ok) { console.error("FATAL: 找不到 jsdom，请先安装：npm install jsdom"); process.exit(2); }
}

const ROOT = path.dirname(__dirname);
let failures = 0;
function assert(cond, label) {
  if (cond) { console.log("  PASS " + label); }
  else { failures++; console.log("  FAIL " + label); }
}

/* ---------- 构造测试课程并生成真实复习页 ---------- */
const courseData = {
  course: "测试课程",
  exam_scope: "第一章",
  mock_minutes: 30,
  knowledge_points: [
    { id: "KP-1-01", chapter: "第一章", name: "测试知识点", priority: 3,
      core: "核心结论", detail: "详细讲解 <b>不应被当作HTML</b>", source: "课件，第1页" }
  ],
  questions: [
    { id: "Q-001", kp_id: "KP-1-01", type: "single_choice", source_type: "ai",
      source_ref: "依据：课件第1页", difficulty: 1, stem: "单选题干一",
      options: [ {key:"A", text:"甲", why:"对"}, {key:"B", text:"乙", why:"错"} ],
      answer: "A", explanation: "EXPL-Q001 解析文本" },
    { id: "Q-002", kp_id: "KP-1-01", type: "single_choice", source_type: "ai",
      source_ref: "依据：课件第2页", difficulty: 1, stem: "单选题干二",
      options: [ {key:"A", text:"甲", why:"错"}, {key:"B", text:"乙", why:"对"} ],
      answer: "B", explanation: "EXPL-Q002 解析文本" },
    { id: "Q-003", kp_id: "KP-1-01", type: "multiple_choice", source_type: "ai",
      source_ref: "依据：课件第3页", difficulty: 2, stem: "多选题干",
      options: [ {key:"A", text:"甲", why:"对"}, {key:"B", text:"乙", why:"错"},
                 {key:"C", text:"丙", why:"对"}, {key:"D", text:"丁", why:"错"} ],
      answer: ["A", "C"], explanation: "EXPL-Q003 解析文本" },
    { id: "Q-004", kp_id: "KP-1-01", type: "fill_blank", source_type: "ai",
      source_ref: "依据：课件第4页", difficulty: 2, stem: "填空题干 ____",
      answer: ["二叉树", "二叉链表"], explanation: "EXPL-Q004 解析文本" },
    { id: "Q-005", kp_id: "KP-1-01", type: "single_choice", source_type: "original",
      source_ref: "某试卷，第1题", difficulty: 2, stem: "原题题干（资料未提供答案）",
      options: [ {key:"A", text:"甲", why:""}, {key:"B", text:"乙", why:""} ],
      explanation: "" }
  ]
};

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "em-page-test-"));
const dataPath = path.join(tmp, "course-data.json");
const htmlPath = path.join(tmp, "review.html");
fs.writeFileSync(dataPath, JSON.stringify(courseData, null, 2));
execFileSync("python3", [path.join(ROOT, "scripts", "build_review_html.py"), dataPath, "-o", htmlPath],
             { stdio: "pipe" });
const html = fs.readFileSync(htmlPath, "utf8");

function makeWindow(seed) {
  return new JSDOM(html, {
    url: "https://localhost/",
    runScripts: "dangerously",
    pretendToBeVisual: true,
    beforeParse(window) {
      window.alert = function () {};
      window.scrollTo = function () {};
      if (seed) {
        for (const k of Object.keys(seed)) window.localStorage.setItem(k, seed[k]);
      }
    }
  });
}
function dumpStorage(window) {
  const out = {};
  for (let i = 0; i < window.localStorage.length; i++) {
    const k = window.localStorage.key(i);
    out[k] = window.localStorage.getItem(k);
  }
  return out;
}
function optBtn(doc, qid, key) {
  return doc.querySelector('#q-' + qid + ' .opt[data-key="' + key + '"]');
}

/* ================= 场景 A + B：主窗口 ================= */
const dom = makeWindow(null);
const { window } = dom;
const doc = window.document;
const T = window.__EM_TEST__;
assert(!!T, "页面暴露测试钩子 __EM_TEST__");
assert(doc.querySelectorAll(".q").length >= 5, "页面渲染出全部题目");
assert(doc.body.innerHTML.indexOf("&lt;b&gt;不应被当作HTML&lt;/b&gt;") >= 0 &&
       !doc.querySelector(".kp b"), "知识点 detail 按纯文本转义渲染（未被解析为 HTML）");

console.log("场景A：统一判题（练习区）");
// A1 单选答对
optBtn(doc, "Q-001", "A").click();
assert(T.getState().answers["Q-001"].correct === true, "A1 练习单选答对记 correct=true");
// A2 多选乱序集合判分
optBtn(doc, "Q-003", "C").click();
optBtn(doc, "Q-003", "A").click();
doc.querySelector('#q-Q-003 .submit-multi').click();
assert(T.getState().answers["Q-003"].correct === true, "A2 多选乱序选择 [C,A] 判对（集合判分）");
// A3 填空多可接受答案 + 规范化
const fill = doc.getElementById("fill-Q-004");
fill.value = " 二叉链表 ";
doc.querySelector('#q-Q-004 .check-fill').click();
assert(T.getState().answers["Q-004"].correct === true, "A3 填空命中第二个可接受答案（去空白规范化）");
// A4 原题无答案：不计分
optBtn(doc, "Q-005", "A").click();
const rec5 = T.getState().answers["Q-005"];
assert(rec5 && rec5.correct === null, "A4 原题无参考答案作答后 correct=null（不自动打分）");
assert(T.getState().mistakes.length === 0, "A4 无答案题不产生错题记录");
assert(doc.getElementById("statsBar").textContent.indexOf("100%") >= 0,
       "A4 正确率分母不含无答案题（3/3 = 100%）");

console.log("场景B：模考与练习分离");
doc.getElementById("mockStart").click();
const att = T.currentAttempt();
assert(!!att && att.questionIds.length === 5, "B1 模考已创建独立 attempt（含全部 5 题）");
// B2 模考中答 Q-002（正确答案 B）：不得出现答案/解析，不得写入练习记录
optBtn(doc, "Q-002", "B").click();
const q2html = doc.getElementById("q-Q-002").innerHTML;
assert(q2html.indexOf("EXPL-Q002") < 0, "B2 模考作答后页面不出现解析");
assert(!/class="opt[^"]*(right|wrong)/.test(q2html), "B2 模考作答后选项无对错标记");
assert(T.getState().answers["Q-002"] === undefined, "B2 模考作答不写练习记录");
assert(T.currentAttempt().answers["Q-002"] === "B", "B2 模考答案存入本场 attempt");
// B3 交卷：只计本场
doc.getElementById("mockSubmit").click();
const done = T.getState().mockAttempts[T.getState().mockAttempts.length - 1];
assert(done.submitted === true, "B3 交卷后 attempt 标记 submitted");
assert(done.score && done.score.scored === 1 && done.score.correct === 1,
       "B3 交卷只计本场（可计分 1 题、答对 1 题），未混入练习的 3 题");
assert(T.getState().answers["Q-001"].correct === true &&
       T.getState().answers["Q-002"] === undefined,
       "B3 练习记录未被模考覆盖（Q-001 仍在、Q-002 仍不在练习区）");
assert(doc.getElementById("mockReport").textContent.indexOf("模拟考试成绩单") >= 0,
       "B3 交卷后生成本场成绩单");

console.log("场景C：导入先校验再保存");
const exported = T.buildExportData();
const before = dumpStorage(window);
const okRes = T.importData(JSON.parse(JSON.stringify(exported)));
assert(okRes.ok === true, "C1 正常导出的数据可再导入恢复");
const badCourse = T.importData({ version: 1, course: "别的课程", answers: {}, mistakes: [] });
assert(badCourse.ok === false && /课程不一致/.test(badCourse.error), "C2 异课程文件被明确拒绝");
assert(JSON.stringify(dumpStorage(window)) === JSON.stringify(before) ||
       window.localStorage.getItem(T.storageKey) === before[T.storageKey],
       "C2 拒绝后 localStorage 中原进度未被覆盖");
const badType = T.importData({ version: 1, course: "测试课程", mistakes: { "Q-001": {} } });
assert(badType.ok === false && /mistakes/.test(badType.error), "C3 mistakes 写成对象被拒绝");
const badId = T.importData({ version: 1, course: "测试课程", answers: { "Q-999": { first: "A", correct: true } } });
assert(badId.ok === false, "C4 引用不存在题目 ID 的文件被拒绝");
const snapshot = dumpStorage(window);

/* ================= 场景 C 续：模拟刷新 ================= */
const dom2 = makeWindow(snapshot);
const T2 = dom2.window.__EM_TEST__;
assert(T2.getState().answers["Q-001"].correct === true, "C5 刷新后原练习进度仍在");
assert(T2.getState().mockAttempts.length === 1 && T2.getState().mockAttempts[0].submitted === true,
       "C5 刷新后模考记录仍在");
assert(dom2.window.document.querySelectorAll(".q").length >= 5, "C5 刷新后页面正常渲染");
dom2.window.close();
window.close();

console.log(failures === 0 ? "\n全部页面回归测试通过" : "\n失败 " + failures + " 项");
process.exit(failures === 0 ? 0 : 1);
