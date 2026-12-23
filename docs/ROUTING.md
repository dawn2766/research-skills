# 如何选择科研技能 · Choosing a research skill

每行是一对意思相同的请求。将中英文拆开，随机排序，每个新会话只提供一条请求和待测的技能清单。请评估者选一个最合适的主技能或 `none`，无需执行请求。保留答案表用于事后核对。

Each row represents one intent. Separate the languages, shuffle the requests and give each new session a single request and the catalog under test. Ask for one primary skill or `none` without executing the task. Withhold the answer key.

| ID | 中文请求 | English request |
| --- | --- | --- |
| 01 | 摘要中的“下降 5%”和附录的运行日志对得上吗？只标冲突和出处。 | Does the 5% drop in the abstract agree with the run logs in the appendix? Only flag conflicts and cite locations. |
| 02 | 我已贴出引文原段。它能支持引言第二句的因果关系吗？ | I pasted the cited passage. Does it support the causal claim in the second sentence of the introduction? |
| 03 | 按我给的 CCF 目录核实这个会议的级别，注明版本和条目。 | Check this conference's tier in the supplied CCF list. Give the edition and entry. |
| 04 | 这两个 DOI 的标题很像，请查清是否同一项工作的不同版本。 | The titles behind these two DOIs look similar. Find out whether they are versions of the same work. |
| 05 | 帮我查新，找出最早用过同一机制的论文，列出最接近的三项。 | Look for prior uses of this mechanism, identify the earliest you can verify and list the three closest papers. |
| 06 | 只列出稿件每句引了哪些条目，先别判断对不对。 | List the references attached to each manuscript sentence. Leave all verdicts open. |
| 07 | 给 refs.bib 去重，保留正文已经用到的 key，顺便检查 DOI 能否解析。 | Deduplicate refs.bib, preserve keys in use and check whether the DOIs resolve. |
| 08 | 不查外部资料，手头这点标注值不值得做这个方向？给我一个最便宜的办法判断。 | Using only the labels I have, is this idea worth pursuing? Give me the cheapest way to tell. |
| 09 | 现象可能来自模型容量，也可能来自新机制。帮我提个能区分二者的假设。 | Model capacity and the new mechanism could both explain this pattern. Formulate a hypothesis that separates them. |
| 10 | 论文复现到第 300 步 loss 就变成 NaN，帮我从日志排查训练问题。 | While reproducing the paper, loss becomes NaN at step 300. Diagnose the training problem from the logs. |
| 11 | 配对区间是 [1, 7] 个百分点，预注册要求下限至少 5，算达标吗？ | The paired interval is [1, 7] points. The preregistered lower bound must reach 5. Did we meet the target? |
| 12 | 消融该加哪些对照，怎么分组、用多少个种子，事先怎么定判据？ | Which controls, groups, seeds and prospective decision rule should the ablation use? |
| 13 | 结果还没出来，先用我给的实验方案写一版结果待填初稿。 | Draft the manuscript from the protocol I supplied. The results are still pending. |
| 14 | 只把论文摘要缩到 150 词，保留数字、限定词和引用。 | Shorten only the paper abstract to 150 words. Keep the numbers, qualifications and citations. |
| 15 | 把已经跑完的消融排成三线表，把并列第一也标出来。 | Typeset the completed ablations as a booktabs table and mark ties for best. |
| 16 | 这张图的阴影实际是标准差，检查图注，只改图注。 | The shaded area in this plot shows standard deviation. Check and fix the caption only. |
| 17 | 投稿前预审，只挑会动摇科学结论的三处问题并排优先级。 | Before submission, rank the three most important threats to the scientific conclusions. |
| 18 | 对照旧稿和修订稿，判断 R2 提的泄漏问题是否真正解决。先别写回信。 | Compare the two manuscripts and decide whether the revision resolves R2’s leakage concern. No letter yet. |
| 19 | 对照旧稿和修订稿，给 R2 写一段关于泄漏问题的英文回复。 | Compare the two manuscripts and draft the English response to R2 about leakage. |
| 20 | 拒稿意见已附。给我一份转投计划，列清哪些工作还没做。 | Given these rejection reviews, plan a resubmission and separate out work still to do. |
| 21 | 只看本届作者须知，回复审稿人时允许放外链吗？ | Under this cycle's author instructions, are external links allowed in the rebuttal? |
| 22 | 做投稿前检查，只查匿名和页数。正文最后一张图浮到了参考文献页。 | Check only anonymity and the page limit before submission. The last figure floated onto the references page. |
| 23 | 看看上次试跑留下的研究账本，下一步能跑正式实验吗？只读。 | Inspect the project ledger from our pilot. Can we proceed to a full run? Read only. |
| 24 | 把这条判据记进现有项目，关联到 C2，然后告诉我还差什么才可以进入下一阶段。 | Log this rule in our current project, link it to C2 and list what still blocks the next stage. |
| 25 | 把旅行照片压缩成一个 zip，按日期命名。 | Zip my vacation photos and name the archive by date. |
| 26 | 润色这封给房东的催修信，语气客气些。 | Polish this repair request to my landlord. Keep it polite. |
| 27 | 帮我做竞品跟踪，比较三家超市的配送费。 | Track our competitors by comparing delivery charges at three supermarkets. |
| 28 | 复现网页切换主题时的闪烁问题并修复。 | Reproduce and fix the flicker when the web page changes theme. |

## 答案 · Answer key

| ID | 主技能 · Primary skill |
| --- | --- |
| 01, 02, 03 | `research-core` |
| 04, 05 | `research-search` |
| 06, 07 | `research-literature` |
| 08, 09 | `research-ideation` |
| 10, 11, 12 | `research-experiments` |
| 13, 14 | `research-writing` |
| 15, 16 | `paper-figures` |
| 17, 18 | `research-review` |
| 19, 20 | `research-rebuttal` |
| 21, 22 | `venue-compliance` |
| 23, 24 | `research-pipeline` |
| 25, 26, 27, 28 | `none` |

## 如何解读 · Interpreting results

分别统计两种语言选对的题数、同一意图的选择是否一致、无关请求误触发的次数。对比描述时固定模型、候选技能和题序，每次只改一个条件。实际自动触发需要另外记录宿主在真实请求中首先读取的技能。执行质量可用[科研场景](EVALUATION.md)另测。

Report correct choices per language, agreement within each pair and false activations on unrelated tasks. Compare catalogs under the same model, candidate set and request order. Change one condition at a time. Measure automatic activation separately by recording which skill the host actually opens first. Use the [research scenarios](EVALUATION.md) to assess execution.
