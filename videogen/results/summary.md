# VideoGenBench results

Generated 2026-11-28. Tables below use: LLM judge (judge:gemini-3.5-flash-lite). All raters on file: judge:gemini-3.5-flash-lite. Each cell: estimate (95% CI, cluster bootstrap over storyboards). 1-5 scales: 5 = strongly agree.

## A. Within one clip (1-5)

| Metric | gemini-omni-flash-1.2 | seedance-1-pro | veo-3.1-lite |
|---|---|---|---|
| Same character start to end | 4.93 (4.80-5.00) | 4.86 (4.71-5.00) | 5.00 (5.00-5.00) |
| Objects and background stay put | 4.79 (4.60-5.00) | 4.79 (4.50-5.00) | 4.57 (4.42-4.71) |
| Smooth, flicker-free motion | 4.79 (4.57-5.00) | 4.79 (4.69-4.92) | 4.43 (3.75-5.00) |
| Animals and objects move realistically | 4.79 (4.60-5.00) | 4.64 (4.20-5.00) | 4.71 (4.46-4.92) |
| Realistic wildlife movement (habitat garden shots) | 4.75 (4.75-4.75) | 4.00 (4.00-4.00) | 4.75 (4.75-4.75) |
| Follows the prompt | 4.86 (4.75-5.00) | 4.21 (3.62-4.77) | 4.71 (4.53-4.93) |
| Sound fits the picture | 4.90 (4.50-5.00) | n/a | 4.75 (4.25-5.00) |
| Real-world control: within-clip consistency | n/a | n/a | n/a |
| Game-style shots: within-clip consistency | 4.83 (4.67-4.97) | 4.81 (4.78-4.83) | 4.67 (4.44-4.81) |

## B. Across the three shots (1-5)

| Metric | gemini-omni-flash-1.2 | seedance-1-pro | veo-3.1-lite |
|---|---|---|---|
| Same character | 5.00 (5.00-5.00) | 4.25 (2.75-5.00) | 4.50 (4.00-5.00) |
| Same art style | 5.00 (5.00-5.00) | 3.75 (2.00-5.00) | 4.75 (4.25-5.00) |
| Same place | 3.75 (2.50-4.75) | 3.50 (2.00-5.00) | 3.50 (2.00-5.00) |
| Reads as one story | 4.00 (3.25-4.75) | 3.00 (2.00-4.00) | 3.75 (3.25-4.00) |
| Story detail carries over (lantern, sign count, errands card...) | 75% (25%-100%) | 50% (12%-88%) | 62% (25%-100%) |

## C. Text and numbers

| Metric | gemini-omni-flash-1.2 | seedance-1-pro | veo-3.1-lite |
|---|---|---|---|
| Requested text or numbers correct | 100% (100%-100%) | 20% (0%-50%) | 100% (100%-100%) |

## D. Repeatability

| Metric | gemini-omni-flash-1.2 | seedance-1-pro | veo-3.1-lite |
|---|---|---|---|
| Same prompt + same seed looks nearly identical | n/a | n/a | n/a |
| Same prompt + new seed looks nearly identical | n/a | n/a | n/a |
| Same prompt, generated again (no seed), looks nearly identical | 0% (0%-0%) | 0% (0%-0%) | 0% (0%-0%) |

## E. Hackathon demo

| Metric | gemini-omni-flash-1.2 | seedance-1-pro | veo-3.1-lite |
|---|---|---|---|
| Clips rated usable in a 1-minute demo | 100% (100%-100%) | 71% (46%-92%) | 86% (67%-100%) |

Note: seeds could not be set for gemini-omni-flash-1.2, seedance-1-pro, veo-3.1-lite (clips made in the web app), so for that model the 'same seed' pair is just a second try with the same prompt, like the 'new seed' pair.

## Storyboards, by hackathon judging criterion

| Storyboard | Serves | Demo-usable shots | Cross-shot character |
|---|---|---|---|
| Community Night Festival | Reddity, Daily Content | 92% | 4.0 |
| Habitat garden wildlife | Delightful UX, Polish | 92% | 4.7 |
| Home Designer | Polish, Delightful UX | n/a | n/a |
| Daily errands | Daily Content, Delightful UX | 67% | 4.7 |
| Travel between towns | Delightful UX, Reddity | n/a | n/a |
| Same street, day to night | Polish, Daily Content | 89% | 5.0 |

## Rater consistency (hidden repeats)

| Question | Pairs | Same score | Within 1 point | Weighted kappa |
|---|---|---|---|---|
| identity | 6 | 100% | 100% | 1.00 |
| objects | 6 | 100% | 100% | 1.00 |
| motion | 6 | 100% | 100% | 1.00 |
| realism | 6 | 100% | 100% | 1.00 |
| prompt | 6 | 100% | 100% | 1.00 |

## Does the LLM judge agree with you?

Not measured yet: rate a sample with `python -m vgbench serve --spot 15`, save the CSV into ratings/, and run the report again.

## Do the automatic measures agree with the ratings?

- Flicker (lower = steadier) vs 'smooth motion' rating: Spearman 0.01 (n = 42)
- Pops vs 'objects stay put' rating: Spearman 0.14 (n = 42)
- Colour difference between shots vs 'same art style' rating: Spearman -0.54 (n = 12)
