#!/usr/bin/env python3
"""Undervisited Radar: rank Roblox games likely to pass 100k visits in 30 days.

Reads one snapshot JSON and writes {"ranked": [...]} with at most 10 eligible
game ids (visits < 25000), likeliest first, or [] when the week looks like a
no-breakout week. Stdlib only, deterministic, no network.
"""
import json
import math
import os
import sys

# --- tuned constants (fitted on the 12 public practice snapshots) ---
SLOPE_CAP = 0.18
SLOPE_FLOOR = -0.05
PRIOR_SLOPE = 0.08
PRIOR_K = 4.0
LEVEL_CAP_MULT = 1.6
FAV_BASE, FAV_GAIN = 0.6, 1.2
SESS_BASE, SESS_GAIN = 0.7, 0.3
YOUNG_DAMP = 0.7
YOUNG_SLOPE = 0.06
PEAK_W = 1.0
PEAK_TH = 0.7
THRESH = 0.9
GATE_MEANLOG = 0.005
GATE_TOP = 1.6
GATE_STRONG = 15
TARGET = 100000
HORIZON = 30


def theil_sen(pts):
    """Robust slope/intercept: median pairwise slope, median intercept."""
    slopes = []
    n = len(pts)
    for i in range(n):
        xi, yi = pts[i]
        for j in range(i + 1, n):
            xj, yj = pts[j]
            slopes.append((yj - yi) / (xj - xi))
    slopes.sort()
    s = slopes[len(slopes) // 2]
    inter = sorted(y - s * x for x, y in pts)[n // 2]
    return s, inter


def score_game(g):
    """Score one eligible game; None when it has no usable history."""
    d = g.get("daily_visits") or []
    pts = [(i, math.log(v)) for i, v in enumerate(d) if v > 0]
    n = len(pts)
    if n == 0:
        return None
    if n >= 3:
        s_raw, inter = theil_sen(pts)
        # shrink the noisy slope estimate toward a typical grower rate
        s = (s_raw * n + PRIOR_SLOPE * PRIOR_K) / (n + PRIOR_K)
    else:
        s = YOUNG_SLOPE
        inter = pts[-1][1]
    # recent level: median of the last 3 days, capped near the fitted level.
    # A game released yesterday has a single nonzero day, so its last-3
    # median would be 0 and the game would be silently dropped; use that
    # one day as its level instead.
    if n == 1:
        level = d[-1]
    else:
        last3 = sorted(d[-3:])
        level = last3[len(last3) // 2]
    if n >= 3:
        fitted = math.exp(inter + s * (len(d) - 1))
        level = min(level, LEVEL_CAP_MULT * fitted)
        level = max(level, 0.3 * fitted)
    if level <= 0:
        return None
    s_eff = min(max(s, SLOPE_FLOOR), SLOPE_CAP)
    if s_eff > 0:
        proj = level * math.exp(s_eff) * (math.exp(s_eff * HORIZON) - 1) / (math.exp(s_eff) - 1)
    else:
        proj = HORIZON * level
    visits = g.get("visits", 0)
    ratio = (visits + proj) / TARGET
    fav = g.get("favorites", 0) / max(visits, 1)
    sess = g.get("avg_session_min", 0) or 0
    ff = FAV_BASE + FAV_GAIN * min(fav / 0.08, 1.0)
    sf = SESS_BASE + SESS_GAIN * min(sess / 20.0, 1.0)
    score = math.log(max(ratio, 1e-6)) + math.log(ff) + math.log(sf)
    if n < 7:
        # very new launches: few days of history, dampen the score
        score *= YOUNG_DAMP
    # fading-spike penalty: last day far below the recent 7-day peak
    if n >= 5:
        peak = max(d[-7:])
        last = d[-1]
        if peak > 0:
            r = last / peak
            if r < PEAK_TH:
                score += PEAK_W * math.log(max(r, 0.15))
    return score, s


def rank(snapshot):
    games = snapshot.get("games") or []
    # platform drift: mean log-ratio of second-half / first-half daily visits
    # across established (ineligible) games. A shrinking platform plus weak
    # growth signals marks a week where nothing breaks out.
    logs = []
    for g in games:
        if g.get("visits", 0) >= 25000:
            d = g.get("daily_visits") or []
            h = len(d) // 2
            first = sum(d[:h])
            last = sum(d[h:])
            if first > 0:
                logs.append(math.log(last / first))
    meanlog = sum(logs) / len(logs) if logs else 0.0
    scored = []
    for g in games:
        if g.get("visits", 0) >= 25000:
            continue
        r = score_game(g)
        if r is None:
            continue
        scored.append((r[0], g["id"], r[1]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    strong = sum(1 for _, _, s in scored if s is not None and s >= 0.10)
    top = scored[0][0] if scored else -99.0
    if meanlog < GATE_MEANLOG and top < GATE_TOP and strong < GATE_STRONG:
        return []
    return [gid for sc, gid, _ in scored if sc > THRESH][:10]


def find_paths():
    """Resolve input/output paths: argv, then /input/*.in -> /output/*.out,
    then stdin/stdout as a last resort."""
    if len(sys.argv) >= 3:
        return sys.argv[1], sys.argv[2]
    if len(sys.argv) == 2:
        return sys.argv[1], None
    try:
        names = sorted(os.listdir("/input"))
        ins = [nm for nm in names if nm.endswith(".in")]
        if ins:
            stem = ins[0][:-3]
            return os.path.join("/input", ins[0]), os.path.join("/output", stem + ".out")
    except OSError:
        pass
    return None, None


def main():
    in_path, out_path = find_paths()
    try:
        if in_path:
            with open(in_path, "r", encoding="utf-8") as fh:
                snapshot = json.load(fh)
        else:
            snapshot = json.load(sys.stdin)
    except Exception:
        snapshot = {"games": []}
    try:
        ranked = rank(snapshot)
    except Exception:
        ranked = []
    text = json.dumps({"ranked": ranked}, separators=(",", ":"))
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
