# A complete research arc, including the part where it goes wrong

This walks one project from question to submission. Every command below is
replayed in order by `skills/research-pipeline/scripts/test_walkthrough_doc.py`,
which fails if a command stops working or a documented exit code is wrong. A line
ending in `# exit N` is expected to fail with that code; everything else must
exit 0.
The arc is not a success story: the pre-registered prediction fails, the
reviewer catches the draft spinning it, and the paper is rebuilt around the
negative result.

Run from the `research-pipeline` skill directory, with `S=scripts/research_state.py`.

## 1. Open the project

```bash
python -X utf8 $S init long-video --question "长视频生成在 >10s 段落上时序一致性为何崩塌" --falsifier "匹配协议下 >10s 段 subject consistency 与 <=5s 段无显著差异" --scope "长视频生成 2024-2026"
python -X utf8 $S next long-video
```

`next` reports what the intake gate needs and prints the command that satisfies it.

## 2. Question and prior art

Leaving `intake` requires the question and its falsifier. Leaving `prior_art`
requires **two** located works and at least one that is not merely background:

```bash
python -X utf8 $S advance long-video --to question
python -X utf8 $S prior long-video --work "CogVideoX-2024" --relation background --locator 10.48550/arXiv.2408.06072
python -X utf8 $S prior long-video --work "Self-Forcing-2025" --relation closest --locator 10.48550/arXiv.2506.08009
python -X utf8 $S advance long-video --to prior_art
python -X utf8 $S gap long-video --text "没有工作在匹配协议下报告 >10s 段的时序一致性衰减曲线" --status verified --basis "Self-Forcing 只报告 5s"
python -X utf8 $S advance long-video --to gap
```

Recording the gap as `assumed` is allowed and honest; it stays an advisory
warning on every gate until verified, and it may not carry a submission claim.

## 3. Hypothesis and pre-registration

```bash
python -X utf8 $S hyp long-video --mechanism "RoPE 在训练长度外推时相位混叠，注意力退化为近似均匀" --prediction ">10s 段注意力熵随长度单调上升，换可外推编码后崩塌消失" --falsifier ">10s 段熵与 <=5s 无差异，或换编码后崩塌依旧"
python -X utf8 $S advance long-video --to hypothesis
python -X utf8 $S prereg add long-video --id P1 --prediction "换 NTK-aware 外推后 >10s 段提升 >=5%" --decision-rule "supported 当且仅当配对 bootstrap 95% CI 排除 0"
python -X utf8 $S prereg add long-video --id P2 --prediction "注意力熵随长度单调上升" --decision-rule "supported 当熵的 Spearman rho > 0.8"
python -X utf8 $S baseline long-video --name "Self-Forcing-2025" --locator 10.48550/arXiv.2506.08009
python -X utf8 $S protocol long-video --data "VBench-Long + 自建 >10s 集" --split "held-out 50 clips" --metric "subject consistency" --runs 3
python -X utf8 $S advance long-video --to design
```

A pre-registration is refused when either `--prediction` or `--decision-rule` is
missing: one that no outcome could contradict is not a test.

## 4. Pilot, then the real run

The pilot exists to kill the idea cheaply, not to prove the code runs:

```bash
python -X utf8 $S advance long-video --to pilot
python -X utf8 $S run long-video --phase pilot --command "python eval_attn_entropy.py --lengths 2,5,10,20" --outcome "熵 rho=0.91，但崩塌未在 pilot 子集复现" --verdict revise
python -X utf8 $S advance long-video --to run
python -X utf8 $S run long-video --phase full --command "python eval_vbench_long.py --runs 3" --seed 0 --config configs/long10s.yaml --outcome ">10s 0.82 vs <=5s 0.91; 熵 rho=0.91"
python -X utf8 $S advance long-video --to analysis
```

## 5. The prediction fails

```bash
python -X utf8 $S claim add long-video --id C1 --text "长视频时序崩塌由位置编码外推失效导致" --asserted
python -X utf8 $S claim set long-video --id C1 --status tested --evidence analysis/entropy_curve.png:1
python -X utf8 $S advance long-video --to claim
python -X utf8 $S prereg compare long-video --id P2 --observed "rho=0.91" --matched yes
python -X utf8 $S prereg compare long-video --id P1 --observed "+2.1%, CI [-0.8,4.9]" --matched no
```

The failed prediction is a result: record what it rules out before touching the
protocol. This is the point where an unguarded agent edits the decision rule.
The CLI refuses to overwrite an existing `prereg` ID; changing the rule requires
adding a new ID or backtracking to `design`, which leaves a record in the ledger.

## 6. The reviewer catches the spin

The first draft claims the mechanism was validated. `research-review` returns
blocking findings, and the `red_team` gate refuses to advance:

```bash
python -X utf8 $S claim set long-video --id C1 --status supported --evidence analysis/entropy_curve.png:1
python -X utf8 $S advance long-video --to write
python -X utf8 $S artifact long-video --path draft/paper.md --kind draft
python -X utf8 $S advance long-video --to red_team
python -X utf8 $S review long-video --round 1 --blocking 2 --major 4
python -X utf8 $S advance long-video --to submit    # exit 1
```

The refusal names the unresolved blocking findings.

## 7. Go back and narrow the claim

```bash
python -X utf8 $S back long-video --to claim --reason "P1 未达预注册决策规则，不能按 supported 断言"
python -X utf8 $S claim set long-video --id C1 --status contradicted --evidence analysis/P1_report.md:1
python -X utf8 $S claim add long-video --id C2 --text "外推失效可解释崩塌方向，但 NTK-aware 改写不足以修复" --asserted
python -X utf8 $S claim set long-video --id C2 --status scope_limited --evidence analysis/P1_report.md:5
```

`back` here is one of the documented re-entries: a claim does not survive
adversarial reading. C1 stays `asserted` while being `contradicted`, because the
paper is the negative result.

## 8. Submit

```bash
python -X utf8 $S advance long-video --to write
python -X utf8 $S advance long-video --to red_team
python -X utf8 $S review long-video --round 2 --blocking 1 --major 2
python -X utf8 $S review long-video --action resolve --round 2 --blocking 1
python -X utf8 $S advance long-video --to submit
python -X utf8 $S venue long-video --name "NeurIPS 2027" --year 2027 --track main --source https://neurips.cc/Conferences/2027/CallForPapers --checked 2026-11-28
python -X utf8 $S checklist long-video --item "page limit" --status pass --evidence "draft:1"
python -X utf8 $S checklist long-video --item "anonymity" --status pass --evidence "draft:1"
python -X utf8 $S checklist long-video --item "limitations section" --status pass --evidence "draft:1"
python -X utf8 $S check long-video
python -X utf8 $S next long-video
```

The venue must be pinned to the current call with the date it was checked; a
remembered rule is not a rule. The submission gate needs at least three
checklist items, none of them `fail`.

## Resuming after a context loss

Read `long-video/STATE.md`, then run `next long-video`. The digest carries the
stage, the question, every claim with its status and evidence count, open
branches, and what currently blocks the next advance. Never reconstruct the stage
from conversation memory.
