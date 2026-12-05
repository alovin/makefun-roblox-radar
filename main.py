#!/usr/bin/env python3
"""Undervisited Radar: pick the under-visited games about to break out.

For every ``<id>.in`` snapshot in the input directory this program writes
``<id>.out`` holding ``{"ranked": [...]}`` -- the ids of the eligible
games (fewer than 25,000 visits) that look most likely to pass 100,000
visits within the 30 days after the snapshot, best guess first.

How the ranking works
---------------------
A logistic-regression model, fitted offline on the competition's public
practice snapshots, scores each eligible game. Its fifteen features
describe the game's level (recent daily visits), its momentum (the
log-linear growth slope over 14 and over 7 days, plus week-over-week
ratios), how trustworthy that momentum is (fit quality, spike ratio,
how many days the game has actually existed), and its staying power
(favorites per visit, average session length, age). The fitted weights
and the feature means/scales used to standardise inputs are embedded
below as constants, so the program is self-contained.

The snapshot as a whole also gets a vote. When the median game's growth
slope is deeply negative the platform is in a dead week where nothing
breaks out, and the honest answer is an empty list. Otherwise the list
length follows the week's strength: 5 picks in a quiet week, 8 in a
normal week, 10 in a viral week -- extra guesses only pay when there
are extra breakouts to find.

Standard library only, no network access, fully deterministic: the same
snapshot always produces byte-identical output.
"""

import json
import math
import os
import statistics
import sys

# Logistic-regression parameters fitted on the practice snapshots:
# W are the weights, MU the per-feature means and SD the per-feature
# scales used to standardise a game's feature vector before scoring.
W = [-1.999163, 0.032282, 0.603005, 0.164238, -0.722676, 0.861154,
     0.490149, 1.374162, -0.89672, -0.095642, -0.107611, 0.117208,
     -1.544182, 0.365412, 0.50541]
MU = [0.0, 8.060291, 0.524672, 1.389871, 3.651685, 4.712229, 4.624823,
      0.081468, 0.077971, 0.418324, 1.082297, 0.6016, 2.134434,
      0.852258, 1.071303]
SD = [1.0, 1.31499, 0.29847, 0.774814, 1.480906, 1.546112, 1.50224,
      0.50567, 0.760605, 0.344963, 1.930075, 1.713467, 2.733557,
      0.287697, 0.423574]

# A game counts as under-visited below this many lifetime visits.
ELIGIBLE_VISITS = 25000
# Below this median growth slope the week is dead: predict nothing.
DEAD_WEEK_SLOPE = -0.014


def log_slope(daily):
    """Least-squares slope and R^2 of log daily visits.

    Only days with visits count (a game released mid-window has leading
    zeros that say nothing about growth). With fewer than two such days
    there is no trend to measure, so both values are zero.
    """
    points = [(day, math.log(max(1, visits)))
              for day, visits in enumerate(daily) if visits > 0]
    if len(points) < 2:
        return 0.0, 0.0
    mean_x = sum(p[0] for p in points) / len(points)
    mean_y = sum(p[1] for p in points) / len(points)
    denom = sum((x - mean_x) ** 2 for x, _ in points)
    slope = (sum((x - mean_x) * (y - mean_y) for x, y in points) / denom
             if denom else 0.0)
    total = sum((y - mean_y) ** 2 for _, y in points)
    residual = sum((y - (mean_y + slope * (x - mean_x))) ** 2
                   for x, y in points)
    r2 = 1 - residual / total if total else 0.0
    return slope, r2


def features(game):
    """The 15 model features for one game, in the fitted order."""
    daily = game["daily_visits"]
    slope14, r2 = log_slope(daily)
    slope7, _ = log_slope(daily[-7:])
    last3 = sum(daily[-3:]) / 3      # mean visits, most recent 3 days
    last7 = sum(daily[-7:]) / 7      # mean visits, most recent 7 days
    first7 = sum(daily[:7]) / 7      # mean visits, first 7 days
    # The 3 days before the most recent 3 (falls back to last3 for the
    # short 7-day snapshots where that window does not exist).
    prev3 = sum(daily[-6:-3]) / 3 if len(daily) >= 6 else last3
    return [
        1.0,                                            # intercept
        math.log1p(game["visits"]),                     # lifetime level
        game["favorites"] / max(1, game["visits"]) * 10,  # staying power
        game["avg_session_min"] / 10,                   # staying power
        math.log1p(game["days_since_release"]),         # age
        math.log1p(last3),                              # recent level
        math.log1p(last7),                              # recent level
        slope14 * 5,                                    # 14-day momentum
        slope7 * 5,                                     # 7-day momentum
        r2,                                             # momentum quality
        math.log(max(0.05, last7 / max(1, first7))),    # week over week
        math.log(max(0.05, last3 / max(1, prev3))),     # 3-day jump
        max(daily) / max(1, last3),                     # spike ratio
        sum(1 for v in daily if v > 0) / 14,            # days alive
        daily[-1] / max(1, last3),                      # latest day
    ]


def breakout_probability(game):
    """Model probability that this game breaks out within 30 days."""
    x = features(game)
    z = sum(w * (value - mu) / sd
            for w, value, mu, sd in zip(W, x, MU, SD))
    return 1 / (1 + math.exp(-z))


def rank_snapshot(snapshot):
    """Ranked breakout picks for one snapshot, best guess first."""
    games = snapshot["games"]
    if not games:
        return []
    # The week's overall drift decides both whether to predict at all
    # and how many picks are worth making.
    median_slope = statistics.median(
        log_slope(g["daily_visits"])[0] for g in games)
    if median_slope < DEAD_WEEK_SLOPE:
        return []  # dead week: nothing breaks out
    if median_slope < 0:
        max_picks = 5    # quiet week
    elif median_slope < 0.02:
        max_picks = 8    # normal week
    else:
        max_picks = 10   # viral week
    eligible = [g for g in games if g["visits"] < ELIGIBLE_VISITS]
    ranked = sorted(eligible, key=breakout_probability, reverse=True)
    return [g["id"] for g in ranked[:max_picks]]


def main():
    """Answer every snapshot in the input directory."""
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), encoding="utf-8") as f:
            snapshot = json.load(f)
        answer = {"ranked": rank_snapshot(snapshot)}
        out_path = os.path.join(out_dir, name[:-3] + ".out")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(json.dumps(answer) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
