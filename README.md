[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/prabowo888888-cmyk/undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/prabowo888888-cmyk/undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar

A small offline program that looks at a snapshot of Roblox games and picks
the ones under 25,000 visits most likely to pass 100,000 visits within the
next 30 days. It reads one snapshot file and writes a short ranked list —
nothing more, nothing fancy, just a careful reading of the numbers.

## How to run

```sh
python3 main.py /input/<id>.in /output/<id>.out
```

With no arguments it finds the snapshot in `/input/*.in` by itself and writes
the answer to `/output/*.out`. It needs nothing but the Python standard
library, finishes in well under a second, and always writes the same bytes
for the same input.

## What it looks at

A game that is about to break out rarely looks spectacular today — its daily
visits are usually still far below what it would need. What matters is the
direction it is heading, and whether that direction can be trusted. The
program therefore scores each eligible game on four ideas:

1. **Sustained growth, not a single good day.** It fits the growth rate of
   the last two weeks on a log scale with a Theil–Sen estimator, which is
   hard for one wild day to drag around, then shrinks that estimate toward
   a typical grower's rate when the history is short. The fitted rate is
   projected thirty days forward from the game's recent level, and the
   result is compared with the visits still needed to reach 100,000.
2. **Staying power.** A high share of visits turning into favorites and
   long average sessions both lift a game's score, because a game people
   keep and play is more likely to keep growing than one they bounce off.
3. **Spikes that are already fading.** If the most recent day sits far
   below the peak of the last week, the game is probably coming down from
   a one-day burst, so its score is cut.
4. **New launches, handled gently.** A game with only a few days of
   history gets its score dampened — a three-day climb is exciting but
   proves much less than two steady weeks.

## Knowing when to say nothing

Some weeks nothing breaks out at all, and in those weeks any pick at all
scores zero. The program watches the platform as a whole: it averages the
drift of daily visits across the established games, the ones already above
25,000 visits. When the platform is shrinking, no candidate stands out
strongly, and few games show real growth, the answer is an empty list.
The gate is deliberately conservative — staying silent on a week where
something did break out would cost the whole test, so it only triggers
when all three signs point the same way.

## Fewer picks, stronger picks

The list stops at ten, but it rarely gets there. A game only joins the list
when its score clears a fixed bar, so a quiet week with two genuine
candidates returns two names instead of ten guesses. Every extra weak pick
would push the good ones down and dilute the score, so the program would
rather say too little than too much.

## Files

- `main.py` — the whole program.
- `README.md` — this file.
- `LICENSE` — MIT.
- `.makefun/owner.json` — the wallet that owns this entry.
