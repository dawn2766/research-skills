<div align="center">

# Research Skills

**11 个可以独立使用的科研技能，一套可以从问题追溯到结论的项目账本。**

**中文** · [English](README.en.md)

[快速开始](#快速开始) · [选择技能](#选择技能) · [项目账本](#项目账本) · [安装与依赖](#安装与依赖) · [测试](#测试)

</div>

## 快速开始

在支持 `SKILL.md` 的智能体中使用。用 [skills CLI](https://skills.sh/) 全局安装到 Codex 和 GitHub Copilot 共用的技能目录。

```bash
npx skills add dawn2766/research-skills -g -a codex github-copilot -y
```

在新会话中直接描述任务，或明确指定技能。下面的请求都可以单独完成。

> **查证据**　用 `$research-core` 核对摘要里的 3 个数字，逐项标出原表、数据划分、单位和差异。只审计，不改稿。

> **解读结果**　用 `$research-experiments` 判断准确率从 80% 到 84% 是否达到预注册的 5 个百分点目标。配对差的 95% 区间是 [1, 7] 个百分点。

> **推进项目**　用 `$research-pipeline` 在当前工作区建立长视频一致性项目，推进到实验设计。实验预算两小时，先不要启动训练。

第二个例子中，观察到的提升是 **4 个百分点**，相对提升是 **5%**。区间整体高于零，但跨过 5 个百分点。若预注册要求区间下限至少为 5，就不能声称达标。这个区别会影响实验结论、图表标注、摘要和审稿回复。

## 选择技能

按需要交付的结果选主技能。一次检索、翻译、制图或审稿可以直接完成。需要跨阶段推进、项目续接或持续记录决策时再启用账本。

| 想解决的问题 | 主技能 | 输出 |
| --- | --- | --- |
| 接着上次的项目做什么？ | [research-pipeline](skills/research-pipeline/SKILL.md) | 当前阶段、缺口、决策和下一步 |
| 数字能对上吗？这篇引用支持原句吗？ | [research-core](skills/research-core/SKILL.md) | 逐条证据、来源定位、冲突和可支持的范围 |
| 这个方向值得做吗？ | [research-ideation](skills/research-ideation/SKILL.md) | 可检验问题、竞争解释和低成本验证 |
| 与最近的工作有何区别？ | [research-search](skills/research-search/SKILL.md) | 可追溯检索、论文版本、覆盖边界和研究空白 |
| DOI、引文编号和文献库怎么整理？ | [research-literature](skills/research-literature/SKILL.md) | BibTeX、引文清单、缺失和重复项 |
| 如何设计、复现和解释实验？ | [research-experiments](skills/research-experiments/SKILL.md) | 对照、协议、代码、实测结果和不确定性 |
| 如何从现有材料写论文？ | [research-writing](skills/research-writing/SKILL.md) | 章节、整稿、翻译、压缩或结果待填稿 |
| 怎样准确展示结果和方法？ | [paper-figures](skills/paper-figures/SKILL.md) | 图、表、方法图及可复现的源文件 |
| 哪些问题会影响论文结论？ | [research-review](skills/research-review/SKILL.md) | 按影响排序的审稿意见、定位和最小修复建议 |
| 如何逐条回应审稿人？ | [research-rebuttal](skills/research-rebuttal/SKILL.md) | 回复信、修订记录和未决问题 |
| 投稿包是否满足本届规则？ | [venue-compliance](skills/venue-compliance/SKILL.md) | 规则来源、文件检查、违规与待核实项 |

例如，“找论文并生成 BibTeX”可组合检索和文献整理。若还要判断某句主张是否成立，再核对原文。DOI 能解析只说明找到了记录。

## 项目账本

以下命令在仓库根目录运行。全局安装后，可将脚本路径换成 `~/.agents/skills/research-pipeline/scripts/research_state.py` 对应的绝对路径。项目应放在自己的工作区。

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py init my-paper --question "新编码能否把长视频主体一致性提高至少 5 个百分点？" --scope "固定生成协议，时长超过 10 秒" --falsifier "配对差的 95% 区间上限低于 5 个百分点"
python -X utf8 skills/research-pipeline/scripts/research_state.py next my-paper
python -X utf8 skills/research-pipeline/scripts/research_state.py advance my-paper --to question
```

```text
intake → question → prior_art → gap → hypothesis → design → pilot
                                                               ↓
submit ← red_team ← write ← claim ← analysis ← run ─────────────┘
```

**推进与回退**　`advance` 检查当前阶段的交付记录。最新试跑结果为 `revise` 或 `kill` 时，正常推进会被阻止。用 `back --to ... --reason ...` 回退后，受影响的旧记录保留供追溯，需要重新核对。对确实不适用的阶段，用 `--force --note "原因"` 记录跳过范围。无说明的强制跳转会被 `check` 标记。

**预测与结论**　在正式运行前通过 `prereg add` 记录预测和判定规则。记录全部正式运行后再用 `prereg compare` 比对。用 `claim add` 或 `claim set` 的 `--prereg P1` 关联必要预测。只有关联的预测都记录为 `matched=yes`，且有证据定位时，才能标为 `supported`。未达标时区分反驳、证据不足与适用范围受限。没有显式关联的主张仍需人工比对。

**续接与权限**　`research.json` 保存实际记录，`STATE.md` 是自动生成的摘要。续接时读摘要，再运行 `next`、`check` 和 `gate`。摘要过期可用 `show --json` 查看原始记录。一次只用一个进程写账本。脚本限制同时开放的探索分支为 3 个，预算和停止条件由智能体按[自主工作约定](skills/research-pipeline/references/autonomy.md)执行。

**验证边界**　程序能检查记录是否存在、状态是否一致。科学推断、来源真实性、实际观察时间和投稿规则需要另行检查。账本是可编辑的本地文件。通过阶段检查不会启动实验或提交论文。

[完整命令与旧账本续接](skills/research-pipeline/references/state.md) · [可逐条运行的合成案例](docs/WALKTHROUGH.md) · [设计依据](docs/DESIGN.md)

## 安装与依赖

通过 CLI 单独安装一项也可以。

```bash
npx skills add dawn2766/research-skills -g -a codex -s research-search -y
```

从本地仓库安装可用以下命令。默认复制到 `~/.agents/skills`，已存在的目录会跳过。更新时先保存自定义修改，`--force` 会替换同名安装。

```bash
python scripts/install.py --list
python scripts/install.py --check
python scripts/install.py
python scripts/install.py --dest /path/to/skills
python scripts/install.py --link
python scripts/install.py --uninstall
```

| 用途 | 依赖 |
| --- | --- |
| 项目账本、安装器、本地引文和文风检查、模板还原 | Python 3.9+ 标准库 |
| `extract_metadata.py`、`doi_to_bibtex.py`、`validate_citations.py --check-dois` | `requests`，查询外部记录时需联网 |
| `plot_figure.py` | `matplotlib`、`pandas`，中文图需本机有可用字体 |
| 编译并检查论文 PDF | 对应的 LaTeX 工具链，按需使用 `pdfinfo`、`pdftotext` 等 |

### 会议模板

[模板缓存](skills/venue-compliance/assets/templates/README.md)包含 139 个会议或出版方目录，来源包括官方、出版方及社区。库中 781 个指针共享底层文件。将所选目录还原到模板库外的新目录或空目录，再对照目标年份、赛道和投稿阶段的官方要求。

```bash
python skills/venue-compliance/assets/templates/resolve_pointers.py CVPR work/cvpr-kit
```

还原器会检查映射和校验和。**缓存的 ICCV 示例实际标注 CVPR 2026**，不能凭目录名确认模板适用性。不要把指针直接复制进稿件目录。

## 测试

```bash
python scripts/install.py --check
python scripts/test_all.py
python scripts/test_all.py -v
python scripts/test_all.py pipeline
```

安装器检查技能名称、描述长度和清单，默认描述上限为 500 个字符，可用 `--desc-cap` 调整。测试涵盖安装后跨目录调用、研究流程回退、文献工具、图表和模板，并在临时工作区逐条重放示例。完整测试需要安装上表中的 Python 可选依赖。缺少依赖时相关用例会跳过。

[提示词场景评估](docs/EVALUATION.md)记录 11 个技能的选用与作答验收标准，可用于新模型或新版本的人工复测。

## 许可

本项目采用 [MIT 许可](LICENSE)。第三方模板归各自权利人所有，使用及再分发前请核对原许可。
