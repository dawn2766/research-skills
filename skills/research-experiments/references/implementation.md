# Implementation, reproduction and debugging

## Reproduce the comparison

Locate the entry point, code revision, configuration, dependency versions, data version, split, evaluation script and expected output. Respect the authorized compute, environment and workspace. Inspect setup instructions before executing anything. Keep downloaded material and credentials out of public run logs.

- Establish a reference run or a small fixture with a known answer. For a crash, capture the smallest reproducer and the first failing operation. Do not require a completed benchmark before fixing a startup error.
- Check sample counts, preprocessing, label order, masks, metric computation and aggregation. Prefer a compatible official evaluation when available. Cross-check a few cases by hand.
- Compare the published result, the local unmodified run and the changed run separately. Record differences in environment, configuration or data. Matching a published value after tuning on the test set invalidates the comparison.

## Diagnose from observations

Choose a probe that discriminates the leading explanations. Change one thing at a time when attributing a cause.

| Symptom | Useful probes |
| --- | --- |
| Loss stalls | Inspect shapes, dtypes, value ranges, gradients, optimizer membership, freezing and detached tensors. Attempt a tiny deterministic fit if the objective permits it. |
| Training diverges | Locate the first non-finite value. Check data outliers, normalization, learning rate, warm-up, precision and loss scaling. |
| Reproduction gap | Compare intermediate tensors and per-example predictions on identical inputs, then bisect config, version and seed differences. |
| Unexpectedly high score | Check overlap, target leakage, model selection and whether evaluation accidentally used training examples. |
| Slow or memory-bound | Profile loading, transfer, compute and synchronization. Separate activation peaks from parameter and optimizer memory. |

A single batch can be impossible to fit with conflicting targets, capacity limits, regularization or a positive loss floor. Failure alone cannot locate a wiring bug. Keep diagnostic changes out of the final comparison.

## Verify the change

Measure throughput or memory under matching hardware, precision, input shape, batch size and concurrency. Warm up, synchronize asynchronous devices for timings, repeat and give the aggregation. Check numerical agreement at a justified tolerance and downstream quality. Report a quality tradeoff if present. A faster single step does not demonstrate faster training to target quality.

Return the patch or finding, exact reproduction command, relevant environment, seed and config, observed checks and remaining uncertainty. Keep interrupted or partial runs labeled. If execution is blocked, give the verified static findings and the smallest unrun check. Never invent before/after measurements.
