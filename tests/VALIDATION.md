# Skill 安装校验记录（官方校验器实测）

- 日期：2026-12-04
- 校验对象：本目录上一级（exam-master 技能根目录，含修订后 SKILL.md）

## 校验器来源

- 工具：OpenAI 官方 skill-creator 的 `quick_validate.py`
- 来源 URL（实际下载地址）：
  `https://raw.githubusercontent.com/openai/skills/main/skills/.system/skill-creator/scripts/quick_validate.py`
- 仓库：`openai/skills`，路径 `skills/.system/skill-creator/scripts/quick_validate.py`
- 依赖：Python 3 + PyYAML（本机已具备）

## 执行命令

```bash
curl -fsSL https://raw.githubusercontent.com/openai/skills/main/skills/.system/skill-creator/scripts/quick_validate.py -o quick_validate.py
python3 quick_validate.py <exam-master 技能目录>
```

## 输出原文

修订后（当前仓库版本）：

```text
$ python3 quick_validate.py ~/workspace/custom-skills/exam-master/
Skill is valid!
(exit code 0)
```

修订前（对照实验：将 frontmatter 还原为旧写法——`compatibility` 顶层、`version`/`author` 未缩进到 `metadata` 下——的临时副本）：

```text
$ python3 quick_validate.py /tmp/skill-before
Unexpected key(s) in SKILL.md frontmatter: author, compatibility, version. Allowed properties are: allowed-tools, description, license, metadata, name
(exit code 1)
```

## 结论

- 旧 frontmatter 确实无法通过 Codex 官方校验：未缩进的 `version`/`author` 被 YAML 解析为顶层键，与顶层 `compatibility` 一起被判为非法键。
- 修订后：`version`、`author` 已缩进到 `metadata:` 之下；`compatibility` 内容已移入 SKILL.md 正文「兼容性」小节，顶层不再保留。官方校验器输出 `Skill is valid!`。

## 未验证项

- **ChatGPT 的 ZIP 上传安装：未验证。** 本次未在 ChatGPT 端实际上传打包 ZIP 安装测试，不得视为已通过；仅完成了 Codex 官方校验器校验。
