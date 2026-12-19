# 法学生考试记忆助手

一个中文 Agent Skill，帮助备考者把教材、课堂笔记和错题整理成**记忆讲义**或 **Anki 卡片**。内含法学考试和中国公务员考试的学习参考。

## 设计思路

我是 QAyong。之前我在 B 站发过一期视频[《法学生如何用 ChatGPT 帮助背书》](https://www.bilibili.com/video/BV158411D7vv/)，聊了一个背书时常遇到的问题：同样是记不住，有时候是没弄懂，有时候是已经懂了，合上书却想不起来。这两种情况，我会用不同的办法来学。

- **模型类知识靠理解和应用。** 比如学债权转让，先用记忆讲义画出谁欠谁的钱，再换一个案例，试着判断谁是债权人、谁是债务人。
- **信息类知识靠压缩和重复。** 比如记诉讼期限，把适用情形和起算条件放在 Anki 卡片正面，合上教材回忆期限，再翻面核对。

一章教材里往往两类知识都有。我会先用讲义把逻辑理顺，再把容易忘的细节做成卡片。

后来，我把视频里讲的这套方法做成了「法学生考试记忆助手」。现在你可以直接把教材、笔记或错题交给它，让它帮你判断哪些地方值得展开讲，哪些内容适合反复练。除了法考和法硕，我也把这套方法用到了国考、省考的备考场景里。

## 安装

在支持从 GitHub 导入 Agent Skills 的客户端中，粘贴本仓库地址。也可以克隆后，按客户端的说明加载包含 `SKILL.md` 的目录。

```sh
git clone https://github.com/QAyong/exam-memorization-coach.git
```

讲义可以直接由模型生成。运行配套脚本需要 Python 3.9 或更高版本。导出 APKG 还需要 `genanki`，可用下文的 `uv` 命令临时加载。

### XTLaw 安装和发布

XTLaw 0.7.2 至 1.0.0 之前的版本可从 [Releases](https://github.com/QAyong/exam-memorization-coach/releases) 下载 `.lexora-extension` 安装。市场收录后也可搜索“法学生考试记忆助手”。如果已通过 GitHub 导入同一个技能，建议只启用一份。

维护者在仓库根目录运行 `python3 xtlaw/build.py` 即可离线打包到 `dist/`，无需安装 Anki 或 Python 第三方库。新增技能资源时同步更新 `xtlaw/build.py` 的 `RESOURCES`。发布时更新 `xtlaw/extension.json` 的版本，保留插件和技能 ID，提交后推送对应的 `vX.Y.Z` 标签。GitHub Actions 校验版本并创建带安装包的 Release。市场仓库独立检查新版本，审核合并后才会向市场用户提供更新。

## 试试看

附上学习材料后，可以直接说：

- 帮我画出债权转让前后的人物关系，用一个例子讲清通知的作用。
- 把这组行测错题做成 Anki 卡片，重点问我什么时候用哪个公式。
- 帮我整理这段申论材料，区分原文事实和可复用的概括表达。
- 我之前学过民法欺诈，看看旧讲义里有什么能帮我理解这次的刑法材料。

## 导出卡片

在仓库根目录运行命令。准备 UTF-8 文件 `cards.json`，每一项依次填写正面和背面。

```json
[
  ["去年产量 100 吨，今年 120 吨，增长量是多少？", "120 − 100 = 20 吨"],
  ["去年产量 100 吨，今年 120 吨，增长率是多少？", "(120 − 100) ÷ 100 = 20%"]
]
```

```sh
uv run --no-project --with genanki==0.13.1 python scripts/export_anki.py cards.json --out 资料分析.apkg
python scripts/export_anki.py cards.json --out 资料分析.tsv
```

APKG 默认使用文件名创建牌组。TSV 导入时选择目标牌组和双字段问答笔记类型。现有导出使用普通问答卡，支持用空格模拟挖空。脚本不会覆盖已有输出文件。

可选的 `python scripts/export_anki.py cards.json --connect "已有牌组名"` 会直接写入本机 Anki。需要先启动 Anki，启用 AnkiConnect，并提供已有牌组和受支持的双字段基础笔记类型。若写入结果不明，请先在 Anki 里检查再重试。

## 关联旧资料

默认在任务工作区的 `study/` 下保存讲义和卡片源文件。跨任务复用时，指定同一个外部学习目录即可。检索示例：

```sh
python scripts/search_memory.py ../study 欺诈 虚假陈述
```

检索脚本按需扫描 `notes/` 中的 Markdown、TXT 和 `cards/` 中的问答 JSON、TSV，更新本地 `index.json`，最多返回 5 条片段。它不会直接读取 Anki 客户端数据库或 APKG。索引可能含题面和标题，请将个人资料保存在公开仓库之外。

## 使用边界

本机 Anki 26.11 引擎已验证示例 APKG 和 TSV 的导入、翻面、评分及重复导入。AnkiConnect 仅做过模拟测试。学习材料由模型生成，法律案例可能超出原文，法条、政策和考试口径请对照对应年份的权威资料。

## 许可

[Apache License 2.0](LICENSE)
