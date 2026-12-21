# A complete research arc with a failed prediction

This is a **synthetic exercise**. All studies, checks, venue rules, measurements and file locators below are illustrative. The CLI records commands and evidence references. It does not run a training job, open the evidence, verify a venue policy or submit a paper.

In a scratch workspace, set `S` to the absolute path of `skills/research-pipeline/scripts/research_state.py` in the repository. For example, in PowerShell use `$S = (Resolve-Path 'skills/research-pipeline/scripts/research_state.py').Path` before changing to the scratch directory. In Bash set `S="$PWD/skills/research-pipeline/scripts/research_state.py"`.

The repository test replays each fenced command in order. A line ending in `# exit N` must return that code. All other commands must exit 0.

## 1. Open the project

```bash
python -X utf8 "$S" init long-video --question "外推编码能否让 >10s 视频的主体一致性提高至少 5 个百分点？" --falsifier "配对 95% 置信区间的上限低于 5 个百分点" --scope "模拟长视频，固定生成与评估协议"
python -X utf8 "$S" next long-video
```

Leaving `intake` requires a question. Leaving `question` requires the scope and falsifier too.

## 2. Scope the gap

```bash
python -X utf8 "$S" advance long-video --to question
python -X utf8 "$S" advance long-video --to prior_art
python -X utf8 "$S" prior long-video --work "模拟研究甲" --relation background --locator prior-art/A.md
python -X utf8 "$S" prior long-video --work "模拟研究乙" --relation closest --locator prior-art/B.md
python -X utf8 "$S" advance long-video --to gap
python -X utf8 "$S" gap long-video --text "所查两篇工作均未在匹配协议下报告 >10s 的编码干预结果" --status verified --basis "prior-art/A.md:12, prior-art/B.md:36"
```

The gap is bounded by the two inspected studies. An assumed gap would remain an advisory on later gates.

## 3. Fix the design before measuring

```bash
python -X utf8 "$S" advance long-video --to hypothesis
python -X utf8 "$S" hyp long-video --mechanism "相位外推误差可能使长段注意力分散" --prediction "改写编码后长段主体一致性提高至少 5 个百分点" --falsifier "配对区间上限低于 5 个百分点"
python -X utf8 "$S" advance long-video --to design
python -X utf8 "$S" baseline long-video --name "模拟研究乙的原编码" --locator prior-art/B.md:36
python -X utf8 "$S" protocol long-video --data "模拟视频集 v1" --split "50 条独立留出提示词，逐条配对" --metric "主体一致性，先按提示词平均三次，再算配对差，单位为百分点" --runs 3
python -X utf8 "$S" prereg add long-video --id P1 --prediction "改写编码后 >10s 段提升 ≥5 个百分点" --decision-rule "按提示词做配对 bootstrap，95% CI 下限≥5 支持，上限<5 反驳，否则不确定"
python -X utf8 "$S" prereg add long-video --id P2 --prediction "原编码下注意力熵与视频长度强正相关" --decision-rule "按设计指定的长度分组均值计算 Spearman rho，rho > 0.8 为达到阈值"
```

P1 is the primary intervention. P2 is a secondary descriptive association. The two answer different questions.

## 4. Check feasibility and record the full run

```bash
python -X utf8 "$S" advance long-video --to pilot
python -X utf8 "$S" run long-video --phase pilot --command "python pilot.py --split dev" --outcome "开发集验证配对关系与指标方向，未使用留出集" --verdict keep
python -X utf8 "$S" advance long-video --to run
python -X utf8 "$S" run long-video --phase full --command "python evaluate.py --runs 3" --seed 0 --config configs/long10s.yaml --outcome "主体一致性从 82.0% 到 84.1%，配对差 +2.1 个百分点，95% CI [-0.8,4.9]；熵 rho=0.91"
python -X utf8 "$S" advance long-video --to analysis
```

A latest verdict of `revise` or `kill` would block normal advancement to a full run.

## 5. Catch an overclaim before drafting

```bash
python -X utf8 "$S" claim add long-video --id C1 --text "长段主体一致性提高至少 5 个百分点" --prereg P1 --asserted
python -X utf8 "$S" claim set long-video --id C1 --status tested --evidence analysis/P1.md:12
python -X utf8 "$S" prereg compare long-video --id P2 --observed "rho=0.91" --matched yes
python -X utf8 "$S" prereg compare long-video --id P1 --observed "+2.1 pp, CI [-0.8,4.9]" --matched no
python -X utf8 "$S" advance long-video --to claim
python -X utf8 "$S" claim set long-video --id C1 --status supported    # exit 2
python -X utf8 "$S" claim set long-video --id C1 --status contradicted
```

The interval excludes the prespecified gain of 5 points. Both a small loss and a small benefit remain compatible with the data. The CLI catches the conflict because C1 explicitly names P1. It cannot infer the connection from arbitrary prose.

## 6. Review the remaining interpretation

Suppose the draft correctly reports the negative result, then claims the association in P2 explains its cause. A reviewer flags this unsupported interpretation.

```bash
python -X utf8 "$S" advance long-video --to write
python -X utf8 "$S" artifact long-video --path draft/paper.md --kind draft
python -X utf8 "$S" advance long-video --to red_team
python -X utf8 "$S" review long-video --round 1 --blocking 1 --note "相关性不足以证明编码失效导致主体一致性下降"
python -X utf8 "$S" advance long-video --to submit    # exit 1
```

## 7. Reassess the claims and revise the draft

```bash
python -X utf8 "$S" back long-video --to claim --reason "撤销因果解释，仅保留干预结果与相关性"
python -X utf8 "$S" advance long-video --to write    # exit 1
python -X utf8 "$S" claim set long-video --id C1 --status contradicted --evidence analysis/P1.md:12
python -X utf8 "$S" claim add long-video --id C2 --text "原编码下，所测长度分组的注意力熵与长度正相关" --prereg P2 --asserted
python -X utf8 "$S" claim set long-video --id C2 --status supported --evidence analysis/P2.md:5
python -X utf8 "$S" advance long-video --to write
python -X utf8 "$S" advance long-video --to red_team    # exit 1
python -X utf8 "$S" artifact long-video --path draft/paper.md --kind draft --note "删除因果归因，报告区间与实际效应阈值"
python -X utf8 "$S" advance long-video --to red_team
python -X utf8 "$S" review long-video --round 2 --blocking 0 --note "修订稿只报告预定干预与描述性相关"
python -X utf8 "$S" advance long-video --to submit
```

Re-entry keeps prior records inspectable. It requires explicit claim reassessment, a fresh draft record and a review of the revised text.

## 8. Check the package

```bash
python -X utf8 "$S" venue long-video --name "ExampleConf" --year 2026 --track main --source https://example.org/mock-call --checked 2026-11-28
python -X utf8 "$S" checklist long-video --item "page limit" --status pass --evidence "submit/count.txt:1"
python -X utf8 "$S" checklist long-video --item "anonymity" --status pass --evidence "review/identity.md:14"
python -X utf8 "$S" checklist long-video --item "limitations" --status unverified
python -X utf8 "$S" gate long-video    # exit 1
python -X utf8 "$S" checklist long-video --item "limitations" --status pass --evidence "draft/paper.md:105"
python -X utf8 "$S" gate long-video
python -X utf8 "$S" check long-video
python -X utf8 "$S" next long-video
```

For a real submission, confirm the official year, track, version and every applicable rule. Three records are only the CLI minimum. The exercise ends with a local check.

## Resume after context loss

Read `long-video/STATE.md`, then run `next long-video` and `check long-video`. Use `show long-video --json` for the authoritative ledger, including earlier iterations and exact source locators.
