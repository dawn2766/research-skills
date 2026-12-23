<div align="center">

# Research Skills

**从选题到投稿，让研究决策与论文结论有据可查。**

**简体中文** · [English](README.en.md)

[技能索引](#技能索引) · [快速开始](#快速开始) · [科研流水线](#科研流水线) · [项目账本](#项目账本) · [验证](#验证)

</div>

Research Skills 为兼容 [Agent Skills](https://agentskills.io/specification) 的智能体提供 **10 个专项技能** 和 **1 个流程协调技能**，均可独立安装，支持中英文。

判断“新方法稳定优于基线”能否写入摘要，需要考察基线的代表性、实验条件的可比性和多次运行的结果。研究者可以单独核查其中一项，也可以用 `research-pipeline` 将结论与基线出处、预设判据和运行记录关联，供评审和返修时复核。

## 技能索引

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

**核查引文**　`research-search` 确认论文及其版本。`research-literature` 生成[引文与书目条目的对应表](skills/research-literature/scripts/audit_citation_support.py)。`research-core` 再对照原文，逐条判断证据是否支持论断。

## 快速开始

安装 Node.js 后，用 [Skills CLI](https://skills.sh/) 在用户目录安装全部 11 个技能。

```bash
npx skills add dawn2766/research-skills --global --skill "*"
```

重新加载技能后，直接描述任务或指定技能名。以下审稿任务可离线完成，无需创建项目。

> 用 `research-review` 审查摘要中“新方法稳定优于基线”的表述。表 1 报告了同一测试集上的准确率，新方法取 10 次运行的最高值 88%，基线取 10 次的平均值 85%。请指出首要问题和必要的补充分析，不改稿。

**审稿意见示例**　表 1 将最高值与均值相比较，3 个百分点的差距不足以支持“稳定优于”。请分别报告两种方法在 10 次运行中的均值和标准差。若两组运行可配对，请同时报告配对差值及其不确定性。

<details>
<summary><strong>单项安装、项目安装与更新</strong></summary>

单独安装实验设计与分析技能。将 `--global` 替换为 `--project` 可将安装范围限定在当前项目。

```bash
npx skills add dawn2766/research-skills --global --skill research-experiments
```

列出仓库中的技能，或只更新从本仓库全局安装的技能。

```bash
npx skills add dawn2766/research-skills --list
npx skills update --global --source dawn2766/research-skills
```

</details>

<details>
<summary><strong>本地安装与目录结构</strong></summary>

每个 `SKILL.md` 定义任务范围、证据要求和交付标准。手动安装时，从 [skills/](skills/) 复制所需的完整子目录，保留配套脚本、参考文档和资源文件。

也可以在仓库根目录运行安装器。先用 `--list` 确认默认位置，再将示例路径替换为智能体实际扫描的目录。

```bash
python scripts/install.py --list
python scripts/install.py --dest "./my-skills"
```

`--dest` 优先于环境变量。安装器默认使用 `~/.agents/skills`，设置了 `AGENTS_HOME` 时优先使用其下的 `skills/`。已有技能默认跳过。使用 `--force` 替换前请备份本地修改。开发时可用 `--link` 创建符号链接，用 `--uninstall` 从指定目录卸载本套技能。

</details>

<details>
<summary><strong>运行依赖与投稿模板</strong></summary>

分析已提供的文本无需 Python。执行脚本、联网检索或写入文件需要相应的工具和权限。

| 功能 | 依赖 |
| --- | --- |
| 本地安装器、项目账本、离线引文检查、[文风检查](skills/research-writing/scripts/check_prose.py)和模板还原 | Python 3.9+ 标准库 |
| 在线文献元数据查询、DOI 转 BibTeX、DOI 解析检查 | `requests` 和网络连接 |
| 使用 [plot_figure.py](skills/paper-figures/scripts/plot_figure.py) 绘图 | `matplotlib`、`pandas` 和支持目标语言的字体 |
| 编译论文与检查 PDF | 相应的 LaTeX 工具链，按需使用 `pdfinfo`、`pdftotext` |

[模板缓存](skills/venue-compliance/assets/templates/README.md)包含历史版本和指针文件。将选定模板还原到缓存外的新目录或空目录，再与目标年份、赛道和投稿阶段的官方模板核对。尤其要注意，缓存中 ICCV 目录的示例标注为 CVPR 2026。

```bash
python skills/venue-compliance/assets/templates/resolve_pointers.py CVPR research-work/cvpr-kit
```

</details>

## 科研流水线

启动跨阶段项目时，指定 `research-pipeline`，给出项目目录、研究问题、已有材料和本轮停止条件。从选题到投稿检查，整个流程分为 [13 个阶段](skills/research-pipeline/SKILL.md#decide-what-to-do-next)。智能体按需调用专项技能，依据[各阶段的证据要求](skills/research-pipeline/references/quality-bar.md)判断何时推进、暂停或回退。

### 模拟案例 · 当实验结果与预测不符

对于时长超过 10 秒的视频，调整位置编码能否将主体一致性提高**至少 5 个百分点**？

1. **选择基线。** `research-search` 核查的两篇论文均未报告相同协议下的比较。团队选取其中最接近的方法作为基线。当前检索范围不足以支持“首次提出”的主张。
2. **确定判据。** `research-experiments` 设计了基于 50 条留出提示词的配对实验。团队事先约定，若配对差的 95% 置信区间上限低于 5 个百分点，则判定原预测与结果不符。
3. **核查结论。** `research-core` 对照预设判据核查分析记录。区间上限为 4.9 个百分点，低于目标值。区间包含 0，尚不能确定效应方向。
4. **修订与复审。** `research-review` 指出，注意力熵与视频长度的相关性不足以解释干预结果。团队重新评估结论，用 `research-writing` 删除因果解释，分别报告两项发现。修订稿经复审后进入投稿检查。

**修订后的结果段**

> 在时长超过 10 秒的视频中，采用原始位置编码时的主体一致性为 82.0%，调整编码后为 84.1%。配对差为 +2.1 个百分点（95% 置信区间 [−0.8, 4.9]）。该区间排除了 5 个百分点或更大的增益，但效应方向仍不确定。在原始编码下，各时长组的平均注意力熵与视频时长呈正相关（Spearman ρ = 0.91）。

[重放完整案例](docs/WALKTHROUGH.md) · [证据与结论的判定规则](docs/DESIGN.md) · [预算与停止条件](skills/research-pipeline/references/autonomy.md)

## 项目账本

在需要跨会话推进的项目中，`research-pipeline` 用本地文件 `research.json` 关联实验判据、结果、证据位置和稿件版本。单项任务或一次性协作无需建账。

- **检查记录冲突。** 在上述案例中，研究者用 `--prereg` 将结论关联到预测，并将比较结果记为不符。此时账本会拒绝将该结论标为 `supported`。关联关系和比较结果都需明确录入。
- **回退修订。** 用 `back` 记录回退原因。回到实验设计阶段需更新方案、重新实验。回到写作阶段可沿用已有测量结果，需登记修订稿并复审。历史记录保留可查。
- **续接项目。** 保留项目目录和原始材料，用 `next` 查看下一步，用 `check` 检查记录间的一致性。`STATE.md` 是可选摘要。若只剩摘要，请找回 `research.json` 或备份。**切勿用 `init --force` 恢复项目**，它会覆盖原有记录。

<details>
<summary><strong>命令行示例 · 创建项目并检查研究问题</strong></summary>

从仓库根目录用 Python 3.9+ 运行以下命令，在 `research-work/demo/` 新建示例项目。单独安装技能时，请将脚本路径替换为已安装的 `research_state.py` 的实际路径。

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py init research-work/demo --question "改动位置编码能否使超过 10 秒的视频主体一致性提高至少 5 个百分点？"
python -X utf8 skills/research-pipeline/scripts/research_state.py advance research-work/demo --to question
python -X utf8 skills/research-pipeline/scripts/research_state.py next research-work/demo
```

首次检查返回 `stage question | gate fail`。账本已记录研究问题，尚需补充研究范围和可推翻假设的观测条件。

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py set-question research-work/demo --scope "固定生成与评估协议，按留出提示词配对" --falsifier "主体一致性配对差的 95% 置信区间上限低于 5 个百分点"
python -X utf8 skills/research-pipeline/scripts/research_state.py next research-work/demo
```

再次检查返回 `stage question | gate pass`。下一阶段为文献检索（`prior_art`）。`next` 只给出建议，`advance` 检查当前阶段后推进。

</details>

[账本脚本](skills/research-pipeline/scripts/research_state.py)检查记录及其关联关系。智能体在授权范围内调用工具检索文献、运行实验或修改稿件。研究者仍需核实原始证据、实验设计和预注册时间。通过检查不会自动投稿。

[账本命令与恢复指南](skills/research-pipeline/references/state.md)

## 验证

在仓库根目录校验技能元数据，测试安装、配套脚本与案例重放。缺少可选依赖时，相关测试会跳过。

```bash
python scripts/install.py --check
python scripts/test_all.py
```

评估智能体的表现时，可用 [28 组中英文对照题](docs/ROUTING.md)检查技能选择，用 [11 个科研场景与验收标准](docs/EVALUATION.md)核对证据使用、推理和执行范围。

## 许可

本项目采用 [MIT 许可](LICENSE)。第三方模板遵循各自的许可条款。
