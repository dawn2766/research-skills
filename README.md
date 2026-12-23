<div align="center">

# Research Skills

**让论文里的关键结论能追溯到原文、数据和实验记录。**

**简体中文** · [English](README.en.md)

[快速开始](#快速开始) · [试用示例](#试用示例) · [技能索引](#技能索引) · [项目账本](#项目账本) · [安装与依赖](#安装与依赖) · [验证](#验证)

</div>

Research Skills 包含 **11 个可独立使用的科研技能**，覆盖选题、文献检索、实验、写作、审稿与投稿检查。每个技能采用 [Agent Skills](https://agentskills.io/specification) 的 `SKILL.md` 目录格式，不绑定特定 Harness 或模型。跨阶段项目可以选用本地账本，换个智能体也能接着做。

## 快速开始

用 [Skills CLI](https://skills.sh/) 全局安装 11 个技能。安装目标取决于 CLI 配置和安装时的选择。

```bash
npx skills add dawn2766/research-skills --global --skill "*"
```

只需解读实验结果时，单独安装 `research-experiments` 即可。

```bash
npx skills add dawn2766/research-skills --global --skill research-experiments
```

重新加载技能后，直接描述任务，或按所在环境的方式选中技能。[其他安装方式](#安装与依赖)

## 试用示例

### 准确率从 80% 提高到 84%，能写「达标」吗？

复制下面的模拟问题即可试用，无需联网或上传文件。没有技能加载功能时，可把 [实验分析说明](skills/research-experiments/SKILL.md) 和问题一起发给模型。

> 同一测试集上，基线准确率为 80%，新方法为 84%。配对差的 95% 置信区间为 [1, 7] 个百分点。预注册要求区间下限至少为 5 个百分点。摘要写着「准确率提升了 5%，达到预设目标」。请判断这句话是否成立，并给出一句可替换的结果描述。

![准确率绝对提升 4 个百分点，相对提升 5%。配对差的 95% 置信区间从 1 到 7 个百分点，跨过 5 个百分点的目标。](docs/accuracy.svg)

**可以写「相对提升 5%」，但不能写「达到预设目标」。** 绝对提升是 4 个百分点（pp），相对提升是 4 ÷ 80 = 5%。区间下限 1 低于门槛，上限 7 又高于门槛，现有证据无法确定真实提升是否达到 5 个百分点。

> **摘要改写**　在该测试集上，准确率从 80% 提高至 84%（配对差为 4 个百分点，95% 置信区间为 1 至 7 个百分点），尚不足以确认提升达到预设的 5 个百分点。

### 换成自己的材料

| 手头的材料 | 可以直接发给智能体的请求 |
| --- | --- |
| 论文与引用原文 | 核对引言第 2 段的因果表述。标出文献版本、页码和相关段落，区分仅支持相关性和未读到全文的情况。只审计，不改稿。 |
| 实验日志与结果表 | 逐行对照表 2 和运行日志，检查有无拿最优值与均值比较的情况。列出可比的行、冲突的行和缺失的记录。 |
| 审稿意见与两版稿件 | 对照两版稿件逐条回复 R2。已完成的修改标出新页码，计划补做的实验单独列出。英文回复限 150 词。 |
| 已有研究项目 | 只读检查这个项目。上次试跑要求修改预处理，现在能开始正式运行吗？给出依据和下一步，不启动训练。 |

## 技能索引

按想拿到的结果选技能，中文和英文都可以。若工具只列出技能名，可以在请求中直接点名。

- **核对引文**　查论文版本用 `research-search`，查引用键和 DOI 用 `research-literature`，判断原文能否支持某句话用 `research-core`。
- **处理消融结果**　判断对照是否公平用 `research-experiments`，排三线表或改图注用 `paper-figures`，写结果段用 `research-writing`。
- **处理审稿意见**　复查问题是否解决用 `research-review`，写回信用 `research-rebuttal`，查本届回复规则用 `venue-compliance`。

| 任务 | 技能 | 典型交付 |
| --- | --- | --- |
| 判断选题 | [research-ideation](skills/research-ideation/SKILL.md) | 可检验的问题、竞争解释和低成本验证方案 |
| 检索文献与查新 | [research-search](skills/research-search/SKILL.md) | 检索路径、论文版本、最接近的工作和覆盖范围 |
| 整理参考文献 | [research-literature](skills/research-literature/SKILL.md) | BibTeX 去重、引用键与 DOI 校验、引文与句子的对应表 |
| 设计与分析实验 | [research-experiments](skills/research-experiments/SKILL.md) | 消融对照、复现代码、训练排错、预注册判据和带不确定性的结果解读 |
| 核对证据 | [research-core](skills/research-core/SKILL.md) | 逐条主张的出处、支持程度和数字冲突，也可核实 CCF 分级 |
| 制作图表 | [paper-figures](skills/paper-figures/SKILL.md) | 统计图、方法图、表格、图注和可复现的源文件 |
| 撰写与修改 | [research-writing](skills/research-writing/SKILL.md) | 根据材料撰写章节、整稿或结果待填初稿，翻译、润色和限长改写 |
| 评审论文 | [research-review](skills/research-review/SKILL.md) | 按影响排序的问题、原文位置、修改建议和复审结果 |
| 回复审稿人 | [research-rebuttal](skills/research-rebuttal/SKILL.md) | 逐点回复、返修说明、转投计划，区分已完成与待做的修改 |
| 检查投稿包 | [venue-compliance](skills/venue-compliance/SKILL.md) | 本届规则出处、文件检查结果、违规与待核实项 |
| 跨阶段推进 | [research-pipeline](skills/research-pipeline/SKILL.md) | 可续接的项目账本、决策依据、当前缺口和下一步 |

## 项目账本

查一篇文献、画一张图或翻译一段话，无需建账。跨阶段研究可用 `research-pipeline` 记录决策。即使换了会话，也能查到当初定的目标、实际测得的结果，以及哪一版稿件接受过评审。

如果智能体能运行 Python 并写入工作区，可以直接用自然语言启动项目。

> 在当前工作区创建一个研究项目，检验提高视频采样频率能否改善长视频的主体一致性。手头有 30 条视频和 2 小时 GPU 预算。先明确研究范围和能推翻假设的观测结果，记录到项目账本后停下，不启动实验。

### 跑一次阶段检查

在仓库根目录用 Python 3.9+ 运行以下命令，新建 `research-work/demo/`。若已单独安装技能，请在自己的工作区运行，将脚本路径换成已安装的 `research-pipeline/scripts/research_state.py` 的实际路径。

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py init research-work/demo --question "新方法能将测试准确率提高至少 5 个百分点吗？"
python -X utf8 skills/research-pipeline/scripts/research_state.py advance research-work/demo --to question
python -X utf8 skills/research-pipeline/scripts/research_state.py next research-work/demo
```

第一次会看到 `stage question | gate fail`。账本已有问题，还缺适用范围和能推翻假设的观测条件。补上两项再检查。

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py set-question research-work/demo --scope "同一留出测试集，按样本配对" --falsifier "配对差的 95% 置信区间上限低于 5 个百分点"
python -X utf8 skills/research-pipeline/scripts/research_state.py next research-work/demo
```

这次会看到 `stage question | gate pass`。下一步是核查相关工作（`prior_art`）。`next` 只给建议，`advance` 才会检查当前阶段并推进。

### 换个会话继续

保留项目目录和原始证据。**恢复项目需要 `research.json`。** `STATE.md` 仅供快速了解进度。如果只剩摘要，先找回原账本或备份。切勿用 `init --force` 恢复，它会覆盖现有记录。

用 `next`、`check` 和 `gate` 核对当前阶段。摘要缺失或过期时，用 `show` 查看最新摘要，或用 `show --json` 查看完整记录。每次只用一个进程写入。

- **试跑遇到问题**　最新试跑标为 `revise` 或 `kill` 时，常规推进会停在试跑阶段。
- **判断结论是否成立**　正式运行前登记判据。用 `--prereg` 关联预测后，只有每项关联预测都与观测相符且结论有证据定位，才能标为 `supported`。未关联的预测需手动核对。
- **回退修改**　用 `back` 记录原因。回到实验设计时需重新登记方案并重做后续实验，回到写作时需重新登记稿件并复审。旧记录保留可查。

账本是可编辑的本地文件。阶段检查只能核对记录及其关系。科学判断、证据真实性和预注册的实际时间仍需独立核实。通过检查不会启动实验或提交论文。

[查看 13 个阶段](skills/research-pipeline/SKILL.md#decide-what-to-do-next) · [完整案例与失败路径](docs/WALKTHROUGH.md) · [命令与旧项目恢复](skills/research-pipeline/references/state.md) · [预算与停止条件](skills/research-pipeline/references/autonomy.md)

## 安装与依赖

技能目录和调用方式由运行环境决定。分析已提供的文本无需 Python。联网查文献、执行脚本和写文件各自需要对应的工具与权限。

| 环境 | 做法 |
| --- | --- |
| 支持 Skills CLI | 使用[快速开始](#快速开始)中的命令。把 `--global` 换成 `--project` 可限于当前项目。 |
| 能加载本地技能目录 | 从 [skills/](skills/) 复制需要的整个子目录，保留 `<技能根目录>/<技能名>/SKILL.md` 及附带的脚本、参考资料和资源。 |
| 只能读取文本 | 提供所需的 `SKILL.md` 正文和相关参考资料。脚本可在本地另行运行，把结果提供给模型。 |

使用 CLI 查看可安装的技能，或只更新从本仓库安装的全局技能。

```bash
npx skills add dawn2766/research-skills --list
npx skills update --global --source dawn2766/research-skills
```

<details>
<summary><strong>本地批量安装与自定义目录</strong></summary>

从仓库根目录运行。把示例路径换成当前智能体实际扫描的目录。

```bash
python scripts/install.py --list
python scripts/install.py --check
python scripts/install.py --dest "./my-skills"
```

`--dest` 优先于环境变量。省略时使用 `AGENTS_HOME` 下的 `skills/`，兼容旧版目录设置，未配置时默认用 `~/.agents/skills`。用 `--list` 确认实际路径。安装器会跳过已有安装，使用 `--force` 替换前请备份本地改动。`--link` 可用于开发，`--uninstall` 从指定目录移除本套技能。

</details>

<details>
<summary><strong>可选依赖与会议模板</strong></summary>

| 用途 | 依赖 |
| --- | --- |
| Skills CLI 安装与更新 | Node.js 和 `npx` |
| 本地安装器、项目账本、离线引文检查、文风检查和模板还原 | Python 3.9+ 标准库 |
| `extract_metadata.py`、`doi_to_bibtex.py`、`validate_citations.py --check-dois` | `requests`，查询外部记录时需联网 |
| `plot_figure.py` | `matplotlib`、`pandas`，绘制中文标签需有相应字体 |
| 编译和检查论文 PDF | 对应的 LaTeX 工具链，按需使用 `pdfinfo`、`pdftotext` 等 |

[模板缓存](skills/venue-compliance/assets/templates/README.md)收录了 139 个会议或出版方目录。部分文件是指针，需先还原到缓存外的新目录或空目录。

```bash
python skills/venue-compliance/assets/templates/resolve_pointers.py CVPR research-work/cvpr-kit
```

还原器校验映射与文件内容。**缓存中的 ICCV 示例实际标注 CVPR 2026。** 使用前请按目标年份、赛道和投稿阶段核对官方模板及规则。

</details>

## 验证

在仓库根目录运行。测试覆盖自定义安装路径、跨目录调用、阶段回退、引文、绘图、模板和完整案例。缺少可选 Python 包时，依赖它们的用例会跳过。

```bash
python scripts/install.py --check
python scripts/test_all.py
```

[设计依据](docs/DESIGN.md)说明如何从证据推导结论。用 [28 组中英文对照题](docs/ROUTING.md)检查技能选择，用 [11 个科研场景](docs/EVALUATION.md)核对判断、证据和执行范围。

## 许可

本项目采用 [MIT 许可](LICENSE)。第三方模板归各自权利人所有，使用与再分发前请核对原许可。
