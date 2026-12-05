# VideoGenBench results

Generated 2026-12-05. Tables below use: LLM judge (judge:gemini-3.5-flash-lite). All raters on file: judge:gemini-3.5-flash-lite, review:Allwin. Each cell: estimate (95% CI, cluster bootstrap over storyboards). 1-5 scales: 5 = strongly agree.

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
| Story detail carries over (lantern, sign count, errands card...) | 75% (25%-100%) | 50% (12%-88%) | 62% (22%-100%) |

## C. Text and numbers

| Metric | gemini-omni-flash-1.2 | seedance-1-pro | veo-3.1-lite |
|---|---|---|---|
| Requested text or numbers correct | 100% (57%-100%) | 20% (0%-62%) | 100% (57%-100%) |

## D. Repeatability

| Metric | gemini-omni-flash-1.2 | seedance-1-pro | veo-3.1-lite |
|---|---|---|---|
| Same prompt + same seed looks nearly identical | n/a | n/a | n/a |
| Same prompt + new seed looks nearly identical | n/a | n/a | n/a |
| Same prompt, generated again (no seed), looks nearly identical | 0% (0%-66%) | 0% (0%-66%) | 0% (0%-66%) |

## E. Hackathon demo

| Metric | gemini-omni-flash-1.2 | seedance-1-pro | veo-3.1-lite |
|---|---|---|---|
| Clips rated usable in a 1-minute demo | 100% (78%-100%) | 71% (45%-92%) | 86% (60%-100%) |

## How sure are we?

- Every range is a 95% interval from resampling the **4 storyboards**. With so few, the ranges are rough: one storyboard more or less can move an estimate a lot, and a bootstrap over 4 groups can only produce a few dozen different resamples.
- For percentages, the range shown is the wider of the storyboard bootstrap and a Wilson interval on the number of clips. So a model that got all of 5 text shots right shows 100% (57-100%), not 100% (100-100%).
- 9 of 47 cells had the same answer for every clip (often all 5s). Their range shows only which storyboards were sampled, not how wrong the rater could be.
- Not in any range: whether the rater (here an LLM judge) is right at all, the judge's leniency, a Google judge rating a Google model, and Veo rewriting prompts (`enhance_prompt`).

## Can we tell the models apart?

Paired on the same storyboards. Of 46 model-vs-model comparisons, **3** have a 95% range that excludes zero; the rest cannot be told apart with this data (a verdict needs at least 3 shared storyboards). With 4 storyboards, treat even those as leads, not proof.

| Metric | Comparison | Difference (95% range) | Verdict |
|---|---|---|---|
| Clips rated usable in a 1-minute demo | gemini-omni-flash-1.2 - seedance-1-pro | +29 pts (+8 pts to +54 pts) | gemini-omni-flash-1.2 higher |
| Follows the prompt | gemini-omni-flash-1.2 - seedance-1-pro | +0.64 (+0.15 to +1.31) | gemini-omni-flash-1.2 higher |
| Objects and background stay put | seedance-1-pro - veo-3.1-lite | +0.21 (+0.08 to +0.31) | seedance-1-pro higher |
| Animals and objects move realistically | gemini-omni-flash-1.2 - seedance-1-pro | +0.14 (-0.33 to +0.60) | can't tell apart |
| Animals and objects move realistically | gemini-omni-flash-1.2 - veo-3.1-lite | +0.07 (-0.19 to +0.46) | can't tell apart |
| Animals and objects move realistically | seedance-1-pro - veo-3.1-lite | -0.07 (-0.53 to +0.29) | can't tell apart |
| Clips rated usable in a 1-minute demo | gemini-omni-flash-1.2 - veo-3.1-lite | +14 pts (+0 pts to +33 pts) | can't tell apart |
| Clips rated usable in a 1-minute demo | seedance-1-pro - veo-3.1-lite | -14 pts (-31 pts to +15 pts) | can't tell apart |
| Follows the prompt | gemini-omni-flash-1.2 - veo-3.1-lite | +0.14 (-0.13 to +0.33) | can't tell apart |
| Follows the prompt | seedance-1-pro - veo-3.1-lite | -0.50 (-1.00 to +0.00) | can't tell apart |
| Game-style shots: within-clip consistency | gemini-omni-flash-1.2 - seedance-1-pro | +0.02 (-0.17 to +0.18) | can't tell apart |
| Game-style shots: within-clip consistency | gemini-omni-flash-1.2 - veo-3.1-lite | +0.17 (-0.02 to +0.41) | can't tell apart |
| Game-style shots: within-clip consistency | seedance-1-pro - veo-3.1-lite | +0.14 (+0.00 to +0.33) | can't tell apart |
| Objects and background stay put | gemini-omni-flash-1.2 - seedance-1-pro | +0.00 (-0.38 to +0.46) | can't tell apart |
| Objects and background stay put | gemini-omni-flash-1.2 - veo-3.1-lite | +0.21 (-0.12 to +0.54) | can't tell apart |
| Reads as one story | gemini-omni-flash-1.2 - seedance-1-pro | +1.00 (+0.00 to +2.25) | can't tell apart |
| Reads as one story | gemini-omni-flash-1.2 - veo-3.1-lite | +0.25 (+0.00 to +0.75) | can't tell apart |
| Reads as one story | seedance-1-pro - veo-3.1-lite | -0.75 (-1.50 to +0.00) | can't tell apart |
| Realistic wildlife movement (habitat garden shots) | gemini-omni-flash-1.2 - seedance-1-pro | +0.75 (+0.75 to +0.75) | too few storyboards (1) |
| Realistic wildlife movement (habitat garden shots) | gemini-omni-flash-1.2 - veo-3.1-lite | +0.00 (+0.00 to +0.00) | too few storyboards (1) |
| Realistic wildlife movement (habitat garden shots) | seedance-1-pro - veo-3.1-lite | -0.75 (-0.75 to -0.75) | too few storyboards (1) |
| Requested text or numbers correct | gemini-omni-flash-1.2 - seedance-1-pro | +80 pts (+50 pts to +100 pts) | too few storyboards (2) |
| Requested text or numbers correct | gemini-omni-flash-1.2 - veo-3.1-lite | +0 pts (+0 pts to +0 pts) | too few storyboards (2) |
| Requested text or numbers correct | seedance-1-pro - veo-3.1-lite | -80 pts (-100 pts to -50 pts) | too few storyboards (2) |
| Same art style | gemini-omni-flash-1.2 - seedance-1-pro | +1.25 (+0.00 to +3.00) | can't tell apart |
| Same art style | gemini-omni-flash-1.2 - veo-3.1-lite | +0.25 (+0.00 to +0.75) | can't tell apart |
| Same art style | seedance-1-pro - veo-3.1-lite | -1.00 (-3.00 to +0.00) | can't tell apart |
| Same character | gemini-omni-flash-1.2 - seedance-1-pro | +0.75 (+0.00 to +2.25) | can't tell apart |
| Same character | gemini-omni-flash-1.2 - veo-3.1-lite | +0.50 (+0.00 to +1.00) | can't tell apart |
| Same character | seedance-1-pro - veo-3.1-lite | -0.25 (-2.00 to +1.00) | can't tell apart |
| Same character start to end | gemini-omni-flash-1.2 - seedance-1-pro | +0.07 (+0.00 to +0.23) | can't tell apart |
| Same character start to end | gemini-omni-flash-1.2 - veo-3.1-lite | -0.07 (-0.20 to +0.00) | can't tell apart |
| Same character start to end | seedance-1-pro - veo-3.1-lite | -0.14 (-0.29 to +0.00) | can't tell apart |
| Same place | gemini-omni-flash-1.2 - seedance-1-pro | +0.25 (-0.75 to +1.50) | can't tell apart |
| Same place | gemini-omni-flash-1.2 - veo-3.1-lite | +0.25 (-0.75 to +1.50) | can't tell apart |
| Same place | seedance-1-pro - veo-3.1-lite | +0.00 (+0.00 to +0.00) | can't tell apart |
| Same prompt, generated again (no seed), looks nearly identical | gemini-omni-flash-1.2 - seedance-1-pro | +0 pts (+0 pts to +0 pts) | too few storyboards (2) |
| Same prompt, generated again (no seed), looks nearly identical | gemini-omni-flash-1.2 - veo-3.1-lite | +0 pts (+0 pts to +0 pts) | too few storyboards (2) |
| Same prompt, generated again (no seed), looks nearly identical | seedance-1-pro - veo-3.1-lite | +0 pts (+0 pts to +0 pts) | too few storyboards (2) |
| Smooth, flicker-free motion | gemini-omni-flash-1.2 - seedance-1-pro | +0.00 (-0.20 to +0.20) | can't tell apart |
| Smooth, flicker-free motion | gemini-omni-flash-1.2 - veo-3.1-lite | +0.36 (+0.00 to +1.00) | can't tell apart |
| Smooth, flicker-free motion | seedance-1-pro - veo-3.1-lite | +0.36 (-0.14 to +1.00) | can't tell apart |
| Sound fits the picture | gemini-omni-flash-1.2 - veo-3.1-lite | +0.15 (+0.00 to +0.36) | can't tell apart |
| Story detail carries over (lantern, sign count, errands card...) | gemini-omni-flash-1.2 - seedance-1-pro | +25 pts (+0 pts to +50 pts) | can't tell apart |
| Story detail carries over (lantern, sign count, errands card...) | gemini-omni-flash-1.2 - veo-3.1-lite | +12 pts (+0 pts to +38 pts) | can't tell apart |
| Story detail carries over (lantern, sign count, errands card...) | seedance-1-pro - veo-3.1-lite | -12 pts (-38 pts to +0 pts) | can't tell apart |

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

These answers come from a review: the person saw the judge's answers before giving their own, so agreement is likely higher than a blind check would show.

Only tasks that both you and the judge rated. Within 1 point and weighted kappa are for 1-5 questions; 'judge minus you' > 0 means the judge is kinder.

| Task | Question | Tasks | Same answer | Within 1 point | Weighted kappa | Judge minus you |
|---|---|---|---|---|---|---|
| clip | identity | 13 | 46% | 85% | 0.00 | 0.92 |
| clip | objects | 13 | 62% | 85% | 0.05 | 0.62 |
| clip | motion | 13 | 54% | 77% | -0.01 | 0.85 |
| clip | realism | 13 | 54% | 92% | 0.49 | 0.54 |
| clip | prompt | 13 | 54% | 85% | 0.29 | 0.62 |
| clip | text | 13 | 100% |  |  |  |
| clip | sound | 13 | 69% |  |  |  |
| clip | demo | 13 | 46% |  |  |  |
| storyboard | character | 2 | 50% | 50% | 0.43 | 1.00 |
| storyboard | style | 2 | 0% | 50% | -0.43 | 1.00 |
| storyboard | place | 2 | 0% | 0% | -1.00 | 0.00 |
| storyboard | state | 2 | 100% |  |  |  |
| storyboard | story | 2 | 0% | 0% | -0.44 | 0.50 |

## Do the automatic measures agree with the ratings?

- Flicker (lower = steadier) vs 'smooth motion' rating: Spearman 0.01 (n = 42)
- Pops vs 'objects stay put' rating: Spearman 0.14 (n = 42)
- Colour difference between shots vs 'same art style' rating: Spearman -0.54 (n = 12)
