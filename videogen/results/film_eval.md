# Finished video evaluation

Two cuts made only from clips already generated (no new credits): **teaser** (the judge's best model per storyboard, shots in storyboard order, clips' own sound) and **hackathon** (the same clips reordered as a day in the game, with a spoken line per shot, captions and title and end cards).

## Automatic checks

| Check | teaser | hackathon |
|---|---|---|
| Length (s), must be < 60 | 48.0 | 54.5 |
| Integrated loudness (LUFS; online video aims for about -14 to -16) | -28.1 | -17.2 |
| True peak (dBFS; keep below -1) | -0.3 | -1.0 |
| Silent stretches over 1 s | 0 | 0 |
| Silent seconds in total | 0 | 0 |
| Black seconds | 0 | 0 |
| Frozen picture outside the cards (s) | 0 | 0 |

Narration timing (planned): 14 of 14 lines are spoken entirely inside their own shot; 1 needed speeding up (at most x1.14); the shortest gap between the end of a line and the next cut is 0.15 s.

Narration as heard by the judge (no script given): word error rate 3%; 13 lines recognised; a heard line starts a median 0.09 s (at most 0.14 s) from its planned start. The judge's timestamps are approximate.

## LLM judge (gemini-3.5-flash-lite, sees and hears the whole video)

1-5 scales: 5 = no problem found; 4 = one small problem you have to look for; 3 = a clearly visible or audible problem or several small ones; 2 = a big problem most viewers would notice; 1 = fails completely.

| Question | teaser | hackathon |
|---|---|---|
| Does each spoken line describe what is on screen at that moment? | 5 | 5 |
| Can every word of the narration be understood over the background sound? | 4 | 5 |
| Do the on-screen captions match the voice, word for word and in time? | no narration | 5 |
| Is there sound all the way through the video? | all the way through | all the way through |
| Do the character and art style stay the same from shot to shot? | 5 | 5 |
| Does the video flow well (cuts, rhythm, not rushed or dragging)? | 4 | 5 |
| After watching once, would a Reddit user know what the game is and what they do in it each day? | 3 | 5 |
| Hackathon criterion Delightful UX: does it look fun and pleasant to play? | 5 | 5 |
| Hackathon criterion Polish: does it look finished and professional (no glitches, garbled text, audio problems)? | 4 | 5 |
| Hackathon criterion Reddity: does it feel made for Reddit and its communities? | 3 | 5 |
| Hackathon criterion Daily Content: does it give a reason to come back every day? | 4 | 5 |
| Does the video show real footage of the game being played (not generated animation)? | no | no |

**teaser**: problems the judge listed:
- 24.0 s: Dialogue audio sounds synthetic and lacks proper mixing with background sounds.
- Its one suggestion: Include gameplay interface or UI elements showing how players interact with the daily tasks to better explain the game mechanics.

**hackathon**: problems the judge listed:
- none
- Its one suggestion: Adding clips of actual Reddit UI or game code would bridge the gap between concept art and playable game.

Caveats: the judge is a Google model judging clips made by Google's Gemini Omni Flash (the only model picked); the hackathon requires real gameplay footage, which neither cut has (generated clips can only be the intro or transitions around it); and the narration voice is Windows' free built-in voice.
