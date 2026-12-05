# Undervisited Radar — Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/alovin/makefun-roblox-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/alovin/makefun-roblox-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for the [make.fun](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) bounty "Undervisited Radar: Rank the Next Roblox Breakout".

`main.py` reads each snapshot of game records from `/input/<id>.in` and
writes `/output/<id>.out` with a ranked list of the eligible games
(under 25,000 visits) most likely to pass 100,000 visits within the
30 days after the snapshot, best guess first.

The ranking comes from a logistic-regression model fitted on the public
practice snapshots. Each game is scored on its level (recent daily
visits), its momentum (log-linear growth slope over 14 and 7 days,
week-over-week ratios), how trustworthy that momentum is (fit quality,
spike ratio, days alive), and its staying power (favorites per visit,
average session length, age). The snapshot's overall drift also matters:
in a dead week, when the median game's growth slope is deeply negative,
the program returns an empty list, and otherwise it returns 5, 8 or 10
picks depending on whether the week looks quiet, normal or viral.

Python 3, standard library only, no network access, deterministic.
