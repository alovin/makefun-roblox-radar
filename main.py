#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot of game records from /input/<id>.in and writes a ranked
list of at most 10 eligible game ids (under 25,000 visits) to
/output/<id>.out: the games likeliest to pass 100,000 visits within the
30 days after the snapshot.

Method: a logistic model fitted on the 12 public practice snapshots.
Features per game capture its level (recent daily visits), its growth
(log-linear slope over 14 and 7 days, week-over-week ratios), how clean
that growth is (fit quality, spike ratio), and its staying power
(favorites per visit, average session length, age). The whole snapshot
also votes: when the median game's growth slope is deeply negative the
platform is in a dead week where nothing breaks out, and the honest
answer is an empty list. List length follows the week's strength:
quiet weeks get 5 picks, normal weeks 8, viral weeks 10.
Standard library only, no network, deterministic.
"""

import json
import math
import os
import statistics
import sys

# Logistic weights, feature means and scales, fitted on the practice set.
W = [-1.999163, 0.032282, 0.603005, 0.164238, -0.722676, 0.861154,
     0.490149, 1.374162, -0.89672, -0.095642, -0.107611, 0.117208,
     -1.544182, 0.365412, 0.50541]
MU = [0.0, 8.060291, 0.524672, 1.389871, 3.651685, 4.712229, 4.624823,
      0.081468, 0.077971, 0.418324, 1.082297, 0.6016, 2.134434,
      0.852258, 1.071303]
SD = [1.0, 1.31499, 0.29847, 0.774814, 1.480906, 1.546112, 1.50224,
      0.50567, 0.760605, 0.344963, 1.930075, 1.713467, 2.733557,
      0.287697, 0.423574]


def log_slope(daily):
    """Slope and R^2 of log daily visits over the days the game existed."""
    pts = [(i, math.log(max(1, v))) for i, v in enumerate(daily) if v > 0]
    if len(pts) < 2:
        return 0.0, 0.0
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    den = sum((x - mx) ** 2 for x, _ in pts)
    slope = sum((x - mx) * (y - my) for x, y in pts) / den if den else 0.0
    ss = sum((y - my) ** 2 for _, y in pts)
    pred = sum((y - (my + slope * (x - mx))) ** 2 for x, y in pts)
    return slope, (1 - pred / ss if ss else 0.0)


def features(game):
    daily = game["daily_visits"]
    slope, r2 = log_slope(daily)
    slope7, _ = log_slope(daily[-7:])
    last3 = sum(daily[-3:]) / 3
    last7 = sum(daily[-7:]) / 7
    first7 = sum(daily[:7]) / 7
    prev3 = sum(daily[-6:-3]) / 3 if len(daily) >= 6 else last3
    return [
        1.0,
        math.log1p(game["visits"]),
        game["favorites"] / max(1, game["visits"]) * 10,
        game["avg_session_min"] / 10,
        math.log1p(game["days_since_release"]),
        math.log1p(last3),
        math.log1p(last7),
        slope * 5,
        slope7 * 5,
        r2,
        math.log(max(0.05, last7 / max(1, first7))),
        math.log(max(0.05, last3 / max(1, prev3))),
        max(daily) / max(1, last3),
        sum(1 for v in daily if v > 0) / 14,
        daily[-1] / max(1, last3),
    ]


def breakout_probability(game):
    x = features(game)
    z = sum(w * (v - mu) / sd for w, v, mu, sd in zip(W, x, MU, SD))
    return 1 / (1 + math.exp(-z))


def rank_snapshot(snapshot):
    games = snapshot["games"]
    median_slope = statistics.median(
        log_slope(g["daily_visits"])[0] for g in games)
    if median_slope < -0.014:
        return []  # a dead week: nothing breaks out
    max_picks = 5 if median_slope < 0 else (8 if median_slope < 0.02 else 10)
    eligible = [g for g in games if g["visits"] < 25000]
    ranked = sorted(eligible, key=breakout_probability, reverse=True)
    return [g["id"] for g in ranked[:max_picks]]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    for name in names:
        with open(os.path.join(in_dir, name), encoding="utf-8") as f:
            snapshot = json.load(f)
        answer = {"ranked": rank_snapshot(snapshot)}
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w", encoding="utf-8") as f:
            f.write(json.dumps(answer) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
