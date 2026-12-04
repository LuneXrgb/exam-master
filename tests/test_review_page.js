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
 *  T1. 模考填空自动保存：输入后不点「保存答案」直接切换题目，答案不丢，
 *     交卷按已填答案计分；练习区同模式问题（未判分输入被重渲染冲掉）一并覆盖。
 *  T2a. 残缺 mockAttempts（缺字段/缺 answers）导入被整体拒绝，存储不变、不崩溃。
 *  T2b. 导出进行中的模考→新窗口导入，倒计时与交卷按钮立即恢复，可继续作答交卷。
 *  T3. 无参考答案题导出统计口径与网页一致：不计入 attempts/correct，单独记 unscored。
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

function makeWindow(seed, installClock) {
  return new JSDOM(html, {
    url: "https://localhost/",
    runScripts: "dangerously",
    pretendToBeVisual: true,
    beforeParse(window) {
      window.alert = function () {};
      window.scrollTo = function () {};
      if (installClock) installClock(window);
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

/* ================= 场景 T1：模考填空自动保存 ================= */
console.log("场景T1：填空输入自动保存（模考 + 练习区同问题核查）");
function tryImport(T, data) {
  try { return T.importData(data); }
  catch (e) { return { ok: false, error: "THREW: " + e.message }; }
}
const dom3 = makeWindow(null);
const w3 = dom3.window, d3 = w3.document, HT1 = w3.__EM_TEST__;
// 练习区核查：填空打了字但没点「判分」，点击其他题选项会触发整页重渲染，输入不应丢失
const pFill = d3.getElementById("fill-Q-004");
pFill.value = "二叉树";
pFill.dispatchEvent(new w3.Event("input", { bubbles: true }));
optBtn(d3, "Q-001", "A").click();
assert(d3.getElementById("fill-Q-004").value === "二叉树",
       "T1 练习区填空未判分时因其他题作答触发重渲染，输入不丢失");
// 模考：填空输入即自动保存，不点「保存答案」直接切换题目
d3.getElementById("mockStart").click();
const mFill = d3.getElementById("fill-Q-004");
mFill.value = "二叉链表";
mFill.dispatchEvent(new w3.Event("input", { bubbles: true }));
assert(HT1.currentAttempt().answers["Q-004"] === "二叉链表",
       "T1 模考填空输入即自动保存到本场作答（无需点保存按钮）");
optBtn(d3, "Q-002", "A").click(); // 直接去答下一题（触发重渲染），不点保存
assert(d3.getElementById("fill-Q-004").value === "二叉链表",
       "T1 模考填空切换到下一题后再切回，答案仍在输入框中");
assert(HT1.currentAttempt().answers["Q-004"] === "二叉链表",
       "T1 切换题目后本场作答中的填空答案未丢失");
d3.getElementById("mockSubmit").click();
const attT1 = HT1.getState().mockAttempts[HT1.getState().mockAttempts.length - 1];
assert(attT1.score && attT1.score.scored === 2 && attT1.score.correct === 1,
       "T1 交卷按已填答案计分（计分 2 题：填空对、Q-002 错），填空不算未作答");
assert(d3.getElementById("mockReport").textContent.indexOf("Q-004：✅ 对") >= 0,
       "T1 成绩单中填空题判为答对而非未作答");
w3.close();

/* ================= 场景 T2a：残缺 mockAttempts 导入被整体拒绝 ================= */
console.log("场景T2a：残缺模考记录导入校验");
const dom4 = makeWindow(null);
const w4 = dom4.window, d4 = w4.document, HT2 = w4.__EM_TEST__;
optBtn(d4, "Q-001", "A").click(); // 先做一点正常进度
const beforeT2 = w4.localStorage.getItem(HT2.storageKey);
const badMock1 = tryImport(HT2, { version: 1, course: "测试课程", mockAttempts: [{ id: "M-1" }] });
assert(badMock1.ok === false && /mockAttempts/.test(badMock1.error),
       "T2a 只含 id 的残缺模考记录被拒绝并指明 mockAttempts");
const badMock2 = tryImport(HT2, { version: 1, course: "测试课程", mockAttempts: [
  { id: "M-1", startedAt: "2026-12-04T10:00:00.000Z", endsAt: Date.now() + 600000,
    questionIds: ["Q-001"], submitted: false, submittedAt: null, score: null } ] }); // 缺 answers
assert(badMock2.ok === false && /mockAttempts/.test(badMock2.error),
       "T2a 缺 answers 的模考记录被拒绝（不会先写入存储再让页面报错）");
assert(w4.localStorage.getItem(HT2.storageKey) === beforeT2,
       "T2a 两次拒绝后 localStorage 原进度未被写入污染");
assert(HT2.getState().mockAttempts.length === 0 && d4.querySelectorAll(".q").length >= 5,
       "T2a 拒绝后页面状态完好、题目正常渲染");
w4.close();

/* ================= 场景 T2b：导入进行中的模考恢复计时界面 ================= */
console.log("场景T2b：导入未交卷模考后恢复倒计时与交卷");
const dom5 = makeWindow(null);
const w5 = dom5.window, d5 = w5.document, HT5 = w5.__EM_TEST__;
d5.getElementById("mockStart").click();
optBtn(d5, "Q-001", "A").click();
const inProgress = HT5.buildExportData();
assert(inProgress.mockAttempts.length === 1 && inProgress.mockAttempts[0].submitted === false,
       "T2b 导出数据包含一场未交卷模考");
w5.close();
const dom6 = makeWindow(null);
const w6 = dom6.window, d6 = w6.document, HT6 = w6.__EM_TEST__;
const resT2b = tryImport(HT6, JSON.parse(JSON.stringify(inProgress)));
assert(resT2b.ok === true, "T2b 进行中模考的进度可正常导入");
const attT2b = HT6.currentAttempt();
assert(!!attT2b && attT2b.answers["Q-001"] === "A", "T2b 导入后模考作答恢复（Q-001 已答 A）");
assert(!d6.getElementById("timer").classList.contains("hidden") &&
       /剩余/.test(d6.getElementById("timer").textContent),
       "T2b 导入后倒计时立即恢复并显示剩余时间");
assert(!d6.getElementById("mockSubmit").classList.contains("hidden"),
       "T2b 导入后交卷按钮立即可见");
optBtn(d6, "Q-002", "B").click(); // 继续作答
d6.getElementById("mockSubmit").click();
const doneT2b = HT6.getState().mockAttempts[HT6.getState().mockAttempts.length - 1];
assert(doneT2b.submitted === true && doneT2b.score &&
       doneT2b.score.scored === 2 && doneT2b.score.correct === 2,
       "T2b 恢复后可继续作答并正常交卷（本场 2 题全对）");
w6.close();

/* ================= 场景 T3：无参考答案题导出统计口径 ================= */
console.log("场景T3：无参考答案题的导出统计与网页口径一致");
const dom7 = makeWindow(null);
const w7 = dom7.window, d7 = w7.document, HT7 = w7.__EM_TEST__;
optBtn(d7, "Q-005", "A").click(); // 无参考答案原题
assert(HT7.getState().answers["Q-005"].correct === null, "T3 网页口径：无答案题作答后 correct=null");
const kpStat = HT7.buildExportData().knowledge_points["KP-1-01"];
assert(kpStat.attempts === 0 && kpStat.correct === 0,
       "T3 导出统计不把无答案题计入 attempts/correct（不算答错）");
assert(kpStat.unscored === 1, "T3 导出统计把无答案题单独记为 unscored=1");
assert(kpStat.status !== "weak", "T3 无答案题不会把知识点状态拖成 weak");
w7.close();

/* ================= 场景 T4：过期恢复与计时器归属 ================= */
console.log("场景T4：过期恢复只结算旧场，旧回调不交新场");
let now = Date.parse("2026-12-04T12:00:00Z");
let nextTimer = 0;
const scheduled = new Map();
const dom8 = makeWindow(null, function (window) {
  window.Date.now = () => now;
  window.setInterval = cb => { scheduled.set(++nextTimer, cb); return nextTimer; };
  window.clearInterval = id => scheduled.delete(id);
});
const w8 = dom8.window, d8 = w8.document, HT8 = w8.__EM_TEST__;
const start8 = () => d8.getElementById("mockStart").click();
const submit8 = () => d8.getElementById("mockSubmit").click();

start8();
const oldCallback = [...scheduled.values()][0];
optBtn(d8, "Q-001", "A").click();
const expired = JSON.parse(JSON.stringify(HT8.buildExportData()));
now = expired.mockAttempts[0].endsAt + 1;
const restored = tryImport(HT8, expired);
const settled = HT8.getState().mockAttempts[0];
assert(restored.ok && settled.submitted && settled.score.correct === 1,
       "T4 导入已超时的模考会结算原有作答");
assert(scheduled.size === 0 && HT8.getState().mockHistory.length === 1,
       "T4 已超时的模考只结算一次且不再注册计时器");
start8();
const fresh = HT8.currentAttempt();
if (oldCallback) oldCallback(); // 模拟取消前已排队的旧回调
assert(fresh && HT8.currentAttempt() === fresh && !fresh.submitted &&
       !d8.getElementById("mockSubmit").classList.contains("hidden"),
       "T4 上一场排队的旧回调不能交新场或更改交卷控件");
submit8();
assert(scheduled.size === 0, "T4 手动交卷清除本场计时器");

start8();
const finishing = HT8.currentAttempt();
now = finishing.endsAt + 1;
const expiryCallback = [...scheduled.values()].at(-1);
if (expiryCallback) expiryCallback();
assert(finishing.submitted && scheduled.size === 0 &&
       HT8.getState().mockHistory.length === 3,
       "T4 正常超时仍会自动交卷一次并停止计时");
w8.close();

/* ================= 场景 T5：取消所有选项不计为答错 ================= */
console.log("场景T5：模考多选全取消按未作答处理");
const dom9 = makeWindow(null);
const w9 = dom9.window, d9 = w9.document, HT9 = w9.__EM_TEST__;
d9.getElementById("mockStart").click();
optBtn(d9, "Q-003", "A").click();
optBtn(d9, "Q-003", "C").click();
optBtn(d9, "Q-003", "A").click();
optBtn(d9, "Q-003", "C").click();
optBtn(d9, "Q-002", "B").click();
d9.getElementById("mockSubmit").click();
const doneT5 = HT9.getState().mockAttempts[0];
assert(d9.getElementById("mockReport").textContent.includes("Q-003：未作答"),
       "T5 多选全部取消显示未作答");
assert(doneT5.score.scored === 1 && doneT5.score.correct === 1,
       "T5 空选项不计分，另一道作答仍正常得分");
assert(!HT9.getState().mistakes.some(m => m.question_id === "Q-003"),
       "T5 多选留空不进入错题本");
assert(HT9.getState().mockHistory[0].answered === 1,
       "T5 模考历史只统计实际作答的题");
w9.close();

console.log(failures === 0 ? "\n全部页面回归测试通过" : "\n失败 " + failures + " 项");
process.exit(failures === 0 ? 0 : 1);
