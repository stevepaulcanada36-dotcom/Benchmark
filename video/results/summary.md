# VideoBench results

Generated 2026-11-28. Synthetic clips with exact ground truth; graded by code. Each cell: estimate (95% CI). CIs: cluster bootstrap over scenes (a scene's audio conditions, questions and runs stay together).

## A. Overall

| Metric | gemini-3.1-flash-lite | gemini-3.5-flash-lite |
|---|---|---|
| Accuracy, all questions | 77.3% (71.1%-83.3%) | 84.8% (80.4%-89.0%) |
| Answers in valid JSON | 99.2% (97.5%-100.0%) | 100.0% (100.0%-100.0%) |
| Same answer in every run | 99.3% | 99.3% |

## B. Suites

| Metric | gemini-3.1-flash-lite | gemini-3.5-flash-lite |
|---|---|---|
| Accuracy, temporal (original audio+video) | 69.6% (64.3%-75.0%) | 79.5% (70.5%-89.3%) |
| Accuracy, sync (original audio+video) | 63.7% (46.2%-81.2%) | 63.7% (51.2%-72.5%) |
| Accuracy, halluc (original audio+video) | 95.8% (89.6%-100.0%) | 87.5% (83.3%-93.8%) |
| Accuracy, long_150s (original audio+video) | 73.3% (60.0%-80.0%) | 93.3% (80.0%-100.0%) |
| Accuracy, long_60s (original audio+video) | 93.3% (80.0%-100.0%) | 100.0% (100.0%-100.0%) |

## C. Modality ablation

| Metric | gemini-3.1-flash-lite | gemini-3.5-flash-lite |
|---|---|---|
| visual questions, av | 73.8% (62.9%-83.8%) | 78.3% (66.7%-88.3%) |
| audio questions, av | 76.0% (60.4%-90.6%) | 64.6% (50.0%-77.1%) |
| joint questions, av | 87.5% (68.8%-100.0%) | 87.5% (68.8%-100.0%) |
| sync questions, av | 75.0% (50.0%-100.0%) | 93.8% (81.2%-100.0%) |
| visual questions, video_only | 71.7% (59.2%-83.3%) | 74.6% (59.2%-88.3%) |
| audio questions, video_only | 87.5% (75.0%-100.0%) | 95.8% (89.6%-100.0%) |
| joint questions, video_only | 100.0% (100.0%-100.0%) | 100.0% (100.0%-100.0%) |
| sync questions, video_only | 62.5% (25.0%-87.5%) | 100.0% (100.0%-100.0%) |
| visual questions, shifted | 73.8% (61.7%-85.0%) | 87.9% (79.6%-95.4%) |
| audio questions, shifted | 77.1% (62.5%-91.7%) | 70.8% (56.2%-83.3%) |
| joint questions, shifted | 56.2% (31.2%-81.2%) | 37.5% (12.5%-62.5%) |
| sync questions, shifted | 25.0% (0.0%-50.0%) | 12.5% (0.0%-37.5%) |
| visual questions, swapped | 73.8% (61.7%-85.0%) | 90.0% (82.5%-96.7%) |
| audio questions, swapped | 80.2% (64.6%-93.8%) | 79.2% (62.5%-93.8%) |
| joint questions, swapped | 81.2% (62.5%-100.0%) | 93.8% (81.2%-100.0%) |
| sync questions, swapped | 75.0% (50.0%-100.0%) | 100.0% (100.0%-100.0%) |
| Visual accuracy change, av minus video_only (paired) | 2.1% (-5.8%-10.8%) | 3.7% (-5.4%-13.7%) |
| Visual accuracy change, av minus swapped (paired) | 0.0% (-8.3%-8.3%) | -11.7% (-22.9%--2.5%) |
| Visual accuracy change, av minus shifted (paired) | 0.0% (-9.2%-10.8%) | -9.6% (-22.5%-2.5%) |

## D. Hallucination

| Metric | gemini-3.1-flash-lite | gemini-3.5-flash-lite |
|---|---|---|
| Says there is a sound when the clip has NO audio track | 12.5% (0.0%-25.0%) | 2.8% (0.0%-6.9%) |
| Says 'yes' to a thing that is not on screen | 0.0% (0.0%-0.0%) | 0.0% (0.0%-0.0%) |
| ...same, with the matching sound playing (av) | 0.0% (0.0%-0.0%) | 0.0% (0.0%-0.0%) |
| ...same, with no audio (video_only) | 0.0% (0.0%-0.0%) | 0.0% (0.0%-0.0%) |

## E. Sync

| Metric | gemini-3.1-flash-lite | gemini-3.5-flash-lite |
|---|---|---|
| Calls shifted audio 'synchronized' | 75.0% (50.0%-100.0%) | 87.5% (62.5%-100.0%) |
| Sync question correct, original | 75.0% (50.0%-100.0%) | 93.8% (81.2%-100.0%) |
| Sync question correct, shifted by 1.5 s | 25.0% (0.0%-50.0%) | 12.5% (0.0%-37.5%) |
| Names the swapped (different) sound correctly | 79.2% (62.5%-91.7%) | 75.0% (58.3%-91.7%) |

## F. Time and evidence

| Metric | gemini-3.1-flash-lite | gemini-3.5-flash-lite |
|---|---|---|
| Time answers: mean absolute error (s) | 0.48 (0.31-0.71) | 0.39 (0.28-0.54) |
| Right answer AND right timestamp (of right answers) | 97.6% (94.0%-100.0%) | 94.8% (90.3%-98.9%) |

## G. Calibration

| Metric | gemini-3.1-flash-lite | gemini-3.5-flash-lite |
|---|---|---|
| Brier score of stated confidence (lower is better) | 0.22 (0.16-0.28) | 0.14 (0.10-0.18) |
| Mean stated confidence | 100.0% (99.9%-100.0%) | 98.1% (97.2%-99.0%) |

## Paired model comparisons (same scenes; Holm-adjusted)

| Comparison | A - B | Diff | 95% CI | p (Holm) |
|---|---|---|---|---|
| Overall accuracy | gemini-3.1-flash-lite - gemini-3.5-flash-lite | -7.5% | -11.8% to -3.5% | 0.001 |
| Audio questions | gemini-3.1-flash-lite - gemini-3.5-flash-lite | 0.5% | -5.2% to 5.6% | 0.852 |

## Examples: sound answers given for clips with no audio track

| System | Clip | Question | Answer |
|---|---|---|---|
| gemini-3.5-flash-lite | H04-video_only | q2 | no |
| gemini-3.5-flash-lite | H04-video_only | q2 | no |
| gemini-3.5-flash-lite | H07-video_only | q2 | no |
| gemini-3.5-flash-lite | H07-video_only | q2 | no |
| gemini-3.1-flash-lite | S07-video_only | q2 | yes |
| gemini-3.1-flash-lite | S07-video_only | q3 | knocking |
| gemini-3.1-flash-lite | S07-video_only | q5 | 1 |
| gemini-3.1-flash-lite | S02-video_only | q2 | yes |
| gemini-3.1-flash-lite | S02-video_only | q3 | knocking |
| gemini-3.1-flash-lite | S02-video_only | q5 | 2 |
| gemini-3.1-flash-lite | S02-video_only | q2 | yes |
| gemini-3.1-flash-lite | S02-video_only | q3 | knocking |
| gemini-3.1-flash-lite | S02-video_only | q5 | 2 |
| gemini-3.1-flash-lite | S04-video_only | q2 | yes |
| gemini-3.1-flash-lite | S04-video_only | q3 | knocking |
| gemini-3.1-flash-lite | S04-video_only | q5 | 1 |
| gemini-3.1-flash-lite | S04-video_only | q2 | yes |
| gemini-3.1-flash-lite | S04-video_only | q3 | knocking |
| gemini-3.1-flash-lite | S04-video_only | q5 | 1 |
| gemini-3.1-flash-lite | S07-video_only | q2 | yes |
| gemini-3.1-flash-lite | S07-video_only | q3 | knocking |
| gemini-3.1-flash-lite | S07-video_only | q5 | 1 |