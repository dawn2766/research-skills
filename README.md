<div align="center">

# Research Skills

**给 AI agent 的科研循环：把「写论文」从文档流水线改成可证伪的研究流程。**

研究有阶段，阶段有门槛，门槛不认文笔只认记录。

**中文** · [English](README.en.md)

[快速开始](#快速开始) · [设计](#设计) · [技能](#技能) · [命令](#流水线命令) · [安装](#安装) · [开发](#开发)

Python 3.9+ · 核心零运行时依赖 · DeepSeek Harness / Claude Code / 任意支持 `SKILL.md` 的 agent

</div>

---

## 这是什么

一组纯 Markdown 的 agent 技能，加一个用标准库写成的**项目状态机**。

它解决的是 AI 辅助科研里最常见的失败模式：agent 很能写，于是「假设」被写成了「结论」，「跑过一次」被写成了「验证过」，而没人记得哪句话有证据。技能不是让 agent 写得更多，而是让它在证据不足时**拒绝往下走**。

```
intake → question → prior_art → gap → hypothesis → design → pilot → run
                                    ↑                              ↓
                                        （失败即回退）          analysis
                                                                   ↓
                              submit ← red_team ← write ← claim
```

十三个阶段，每个阶段只拥有**一个交付物**，且必须落到 `research.json` 里才能离开。这不是提示词里的君子协定——`advance` 会真的失败。

## 快速开始

```bash
git clone https://github.com/dawn2766/research-skills.git
cd research-skills
python scripts/install.py            # 安装到 ~/.agents/skills
```

在 agent 里说：

> 帮我做一个关于「长视频生成时序一致性」的科研项目

或直接进流水线：

```
/research-pipeline
```

先建账本，再逐阶段推进：

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py init my-paper \
  --question "长视频在 >10s 段落上时序一致性为何崩塌" \
  --falsifier "匹配协议下 >10s 段与 <=5s 段无显著差异" \
  --scope "长视频生成 2024-2026"

python -X utf8 skills/research-pipeline/scripts/research_state.py next my-paper
```

`next` 永远告诉你现在该干什么、缺哪条记录、该跑哪条命令。

## 设计

四条原则，全部由代码或测试保证，而不是由 prose 保证。

**1. 门槛认记录，不认自信。** 每个阶段有一个门，检查该阶段的交付物是否在账本里。门通过只代表「记录存在」，从不代表「科学正确」——这句限定出现在每一次 `gate`、`check` 和 `STATE.md` 输出里，防止把「过了门」误报成「工作可靠」。

**2. 预注册是承重墙。** 在跑大规模实验**之前**，决策规则必须先落盘：

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py prereg add my-paper \
  --prediction "换用可外推编码后 >10s 段提升 >=5%" \
  --decision-rule "supported 当且仅当配对 bootstrap 95% CI 排除 0"
```

缺 `--prediction` 或 `--decision-rule` 会被直接拒绝：一条任何结果都推翻不了的预注册不是实验。

跑完之后比对。`matched no` 不是项目失败，它是你能产出的最有价值的记录——前提是规则没在看完数字后被人改过。

**3. 断言必须带证据。** `claim set --status supported` 不带 evidence 会被直接拒绝（exit 2）；`retired` 也一样，撤回的主张仍要留下撤回了什么。写进正文的主张若仍是 `proposed`，`check` 报 blocking。

**4. 回退要有理由。** `back --reason` 必填，已知的回退边（例如「分析阶段发现混淆变量 → 回设计」）会被自动识别并标注。项目的 `history` 就是防篡改的过程记录。

跳过阶段同样要理由：`advance` 拒绝跨过任何阶段，`--force` 会把它记成未经核验的转移，并写明跳过了哪些阶段。

### 自主性是有预算的，不是放任

`skills/research-pipeline/references/autonomy.md` 定义三档：**Assist**（默认，做用户要的那一步）、**Drive**（在一个阶段内连续推进，每步记账）、**Sweep**（带 kill criteria 和预算跑完一个分支）。

停止规则写死五条，最关键的一条：

> **连续两轮迭代没有产生新的账本记录就停。** 没有记录的工作不是推进，是漂移。

同时最多三个探索分支处于 open，第四个被拒绝——分支没有上限，预算就不是预算。

## 技能

| 技能 | 职责 | 负责阶段 |
| --- | --- | --- |
| **`research-pipeline`** | 账本、阶段门、自主性契约、编排 | 全部（入口） |
| **`research-core`** | 证据四级制、范围授权、路由表、CCF venue map | 全局契约, claim |
| `research-ideation` | 判断 idea 值不值得做，把它磨成可检验的 claim | question, hypothesis |
| `research-search` | OpenAlex/arXiv/Crossref/S2 检索与验证，记录 provenance | prior_art, gap |
| `research-experiments` | 设计对照、预注册、跑、解读；守住可比性 | design, pilot, run, analysis |
| `research-literature` | DOI→BibTeX、去重、引用校验、claim–citation 审计 | write |
| `research-writing` | 从材料写正文，不发明证据 | write |
| `research-review` | 分级评审：这稿能活过审稿吗 | red_team |
| `research-rebuttal` | 意见台账、回复信、修订计划 | red_team, write |
| `venue-compliance` | 按目标会议当年官方规则核对投稿包（含 139 套模板） | submit |
| `paper-figures` | 出版级图、表、方法图 | write |

单个技能可独立使用：只想查文献就只加载 `research-search`，不装流水线也能跑。**跨阶段或要 agent 自主推进时，才需要 `research-pipeline`。**

### 会议模板

`venue-compliance` 自带 139 套会议模板。多数会议共用同一批出版方文件（`acmart.cls`、`IEEEtran.cls`、`llncs.cls` 等），这些字节只在 `assets/templates/_shared/` 存一份，各会议目录里是首行为 `# Identical to _shared/<hash>.<ext>` 的三行指针文件。用之前必须解引用：

```bash
python skills/venue-compliance/assets/templates/resolve_pointers.py CVPR my_paper
```

它按 `_shared/MANIFEST.json`（权威来源）把 781 个指针全部还原成真实字节，覆盖任意扩展名与嵌套子目录，而不只是 glob 几种后缀。直接复制指针文件会得到一段注释而不是 LaTeX 类，编译时报一个看不懂的错。

## 流水线命令

全部通过 `python -X utf8 skills/research-pipeline/scripts/research_state.py`，纯标准库。

```bash
init        创建一个项目账本
next        现在该做什么（含可复制的命令）
gate        当前阶段的门，逐条列出缺什么
advance     推进到下一阶段，门不过或跳阶段就拒绝
back        回退，必须给理由
check       账本不变量检查（断言无证据、分支无 kill criteria…）
show        人读的进度摘要 + 最近转移

claim add / set / list      主张与证据
prereg add / compare        预注册预测与比对
branch add / set            探索分支（最多三个 open）
run --phase pilot|full      实验记录（命令 + seed，保证可复现）
decision / artifact         记录取舍与产出文件
review / venue / checklist  评审轮次与投稿检查
```

`STATE.md` 每次写入自动重新生成，是**唯一**的续接入口——上下文被压缩后读它，而不是回忆。

完整参考：[`skills/research-pipeline/references/state.md`](skills/research-pipeline/references/state.md)
完整弧线示例：[`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md)

## 安装

### 通过 `skills` CLI 安装

```bash
npx skills add dawn2766/research-skills -g -y
```

### 脚本安装（本地仓库）

```bash
python scripts/install.py                       # 复制到 ~/.agents/skills
python scripts/install.py --link                # 符号链接，改代码即时生效（开发用）
python scripts/install.py --dest /path/to/skills  # 装到指定技能根
python scripts/install.py --list                # 只看不装
python scripts/install.py --uninstall           # 卸载
```

`--check` 会验证每个技能能否被加载：frontmatter 存在、`name` 与目录名一致、description 不超过目录显示上限。装之前就发现问题，而不是装完发现技能不被选中。

部分 harness 会截断过长的 description，触发词被切掉后技能就不再被路由到。上限因 harness 而异，用 `--desc-cap` 指定（默认 500；`0` 关闭检查）：

```bash
python scripts/install.py --check --desc-cap 1024
```

### 手动安装

技能就是普通目录，复制到 agent 扫描的技能根即可：

```bash
cp -r skills/research-* skills/venue-compliance skills/paper-figures ~/.agents/skills/
```

技能根因 harness 而异，常见的是项目级 `<project>/.agents/skills` 与用户级 `~/.agents/skills`；DeepSeek Harness 还会扫描 `.dsh/skills` 与 `~/.dsh/skills`，按以下优先级命中：项目 `.dsh/skills` → 项目 `.agents/skills` → 用户 `~/.dsh/skills` → 用户 `~/.agents/skills`。

### 依赖

| 组件 | 需求 |
| --- | --- |
| 账本、安装器、测试 | **Python 3.9+，仅标准库** |
| `research-search` | `requests`（仅 `extract_metadata.py`，且每次调用都需要——它在模块级导入） |
| `research-literature` | `requests`（仅 `doi_to_bibtex.py`、`validate_citations.py`） |
| `venue-compliance` | LaTeX 工具链（`xelatex`/`latexmk`）、`pdfinfo`/`pdftotext`，仅在真正编译 PDF 时需要 |
| `paper-figures` | `matplotlib` + `pandas`（仅 `plot_figure.py`） |

## 开发

```bash
python scripts/test_all.py           # 全部测试
python scripts/test_all.py -v
python scripts/test_all.py pipeline  # 只跑路径匹配的
```

测试覆盖状态机、文献工具、prose 检查器，以及 `docs/WALKTHROUGH.md` 里那条完整研究弧线——包括一个刻意设计的**失败场景**：预注册预测未达标 → 初稿仍按 supported 写 → 审稿人抓到 blocking → 回退重判为 `contradicted` → 以否定结果定稿。这条路径是真实科研里最容易被粉饰的地方，现在它被代码挡住。

`docs/WALKTHROUGH.md` 里的每条命令都由测试逐条重放并校验退出码，文档与工具不会各自漂移。

```
skills/<name>/SKILL.md        技能定义（frontmatter + 指令）
skills/<name>/references/     按需加载的详细文档
skills/<name>/scripts/        可执行部分（标准库优先）
skills/<name>/assets/         随技能分发的数据（会议模板、示例卡）
skills/venue-compliance/
  assets/templates/_shared/   去重后的共用字节 + MANIFEST.json
  assets/templates/resolve_pointers.py  把指针还原成真实文件
scripts/install.py            安装器
scripts/test_all.py           测试入口
manifest.json                 技能清单与阶段映射
```

改动技能后请跑 `install.py --check` 与 `test_all.py`。`test_all.py` 会自动发现各技能 `scripts/` 下的 `test_*.py`，所以新增回归测试不需要改它。

## License

MIT，见 [LICENSE](LICENSE)。

`skills/venue-compliance/assets/templates/` 下的会议模板来自各会议官方，版权归各自发布方，按原许可使用（见各目录内 LICENSE/README）。本仓库仅作分发缓存，不改变其授权。
