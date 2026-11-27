# A complete research arc, including the part where it goes wrong

This walks one project from question to submission. It is the scenario in
`skills/research-pipeline/scripts/test_walkthrough.py`, so every step below is
also a regression test.

The arc is deliberately not a success story: the pre-registered prediction
fails, the reviewer catches the draft spinning it, and the paper is rebuilt
around the negative result. That is the path this repo exists to support.

## 1. Open the project

```bash
S=skills/research-pipeline/scripts/research_state.py

python $S init long-video \
  --question "长视频生成在 >10s 段落上时序一致性为何崩塌" \
  --falsifier "匹配协议下 >10s 段 subject consistency 与 <=5s 段无显著差异" \
  --scope "长视频生成 2024-2026"

python $S next long-video
```

`next` reports what the intake gate needs and prints the command to satisfy it.

## 2. Question and prior art

A question without a falsifier cannot drive the loop, and `advance` says so:

```bash
python $S advance long-video --to question
```

Locate the nearest competitor, not just the neighbours:

```bash
python $S prior long-video --work "Self-Forcing-2025" --relation closest \
  --locator 10.48550/arXiv.2506.08009

python $S gap long-video \
  --text "没有工作在匹配协议下报告 >10s 段的时序一致性衰减曲线" \
  --status verified --basis "Self-Forcing 只报告 5s"
```

Recording the gap as `assumed` is allowed and honest; it stays an advisory
warning on every gate until verified. It may not carry a submission claim.

## 3. Pre-register before running

```bash
python $S hyp long-video \
  --mechanism "RoPE 在训练长度外推时相位混叠，注意力退化为近似均匀" \
  --prediction ">10s 段注意力熵随长度单调上升，换可外推编码后崩塌消失" \
  --falsifier ">10s 段熵与 <=5s 无差异，或换编码后崩塌依旧"

python $S prereg add long-video --id P1 \
  --prediction "换 NTK-aware 外推后 >10s 段提升 >=5%" \
  --decision-rule "supported 当且仅当配对 bootstrap 95% CI 排除 0"
```

## 4. Pilot, then the real run

The pilot exists to kill the idea cheaply, not to prove the code runs:

```bash
python $S run long-video --phase pilot \
  --command "python eval_attn_entropy.py --lengths 2,5,10,20" \
  --outcome "熵 rho=0.91，但崩塌未在 pilot 子集复现" --verdict revise
```

## 5. The prediction fails

```bash
python $S prereg compare long-video --id P2 --observed "rho=0.91" --matched yes
python $S prereg compare long-video --id P1 --observed "+2.1%, CI [-0.8,4.9]" --matched no
# -> the prediction failed. That is a result: record what it rules out
#    before touching the protocol.
```

This is where an unguarded agent edits the decision rule. The ledger already
holds the rule, so the edit would be visible in `history`.

## 6. The reviewer catches the spin

The first draft claims the mechanism was validated. `research-review` returns
two blocking findings, and the `red_team` gate refuses to advance:

```
cannot leave red_team: gate FAIL
  FAIL no unresolved blocking finding: round 1: 2 blocking finding(s) unresolved
```

## 7. Go back and narrow the claim

```bash
python $S back long-video --to claim --reason "P1 未达预注册决策规则，不能按 supported 断言"
# -> this is a known re-entry: a claim does not survive adversarial reading

python $S claim set long-video --id C1 --status contradicted --evidence analysis/P1_report.md:1
python $S claim add long-video --id C2 \
  --text "外推失效可解释崩塌方向，但 NTK-aware 改写不足以修复" --asserted
python $S claim set long-video --id C2 --status scope_limited --evidence analysis/P1_report.md:5
```

C1 stays `asserted` while being `contradicted`: the paper is the negative result.

## 8. Submit

```bash
python $S venue long-video --name "NeurIPS 2027" --year 2027 --track main \
  --source https://neurips.cc/Conferences/2027/CallForPapers --checked 2026-11-28
python $S checklist long-video --item "page limit" --status pass --evidence "pdfinfo: 9 pages"
```

The venue must be pinned to the current call with the date it was checked; a
remembered rule is not a rule.

## Resuming after a context loss

Read `long-video/STATE.md`, then:

```bash
python $S next long-video
```

The digest carries the stage, the question, every claim with its status and
evidence count, open branches, and what currently blocks the next advance. Never
reconstruct the stage from conversation memory.
