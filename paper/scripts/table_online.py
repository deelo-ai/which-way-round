"""Prints Table 2 of the paper (eleven robots without central planning) from the saved runs in online/results; nothing is simulated.

Counts: teams whose oldest news is above 600 minutes at some time of the measured window, and for at least half of it.  Age of the news (time
mean, median over teams) and team deviation (mean over teams) cover the teams that are never above 600 minutes.
Usage: python table_online.py"""
import numpy as np

from common import RESULTS, read

CUT = 600
WAVES = "8 periods, second chance after two misses in a row (the rule)"


def block(title, file, column, value, rules):
    print("\n%s\n  %-46s %8s %8s %6s %8s %10s" % (title, "", "above", "half of", "teams", "age", "deviation"))
    print("  %-46s %8s %8s %6s %8s %10s" % ("", "600 min", "the time", "", "(min)", "(mHz)"))
    rows = [r for r in read(RESULTS / file) if r[column] == value]
    for name, rule in rules:
        r = [r for r in rows if r["rule"] == rule and float(r.get("peak_before") or 0) < CUT]       # in working order before the event, if there is one
        peak, share, age, deviation = (np.array([float(q[c]) for q in r]) for c in ("staleness_peak", "old_share", "staleness", "deviation"))
        fine = peak < CUT
        print("  %-46s %8d %8d %6d %8.0f %10.2f" % (name, (share > 0).sum(), (share >= 0.5).sum(), len(r), np.median(age[fine]), 1000 * deviation[fine].mean()))


print("No fault, preferred speeds on the grid of the paper: teams in which news reaches everybody and nobody is cut off")
rows = read(RESULTS / "connected.csv")
for name, method in (("max-consensus as published", "max-consensus"), ("max-consensus, repaired", "max repaired"), ("express waves, K = 4", "waves"), ("role-based accommodation, our version", "role-based")):
    r = [r for r in rows if r["method"] == method]
    print("  %-46s %3d of %d" % (name, sum(float(q["informed_at"]) >= 0 and float(q["staleness_peak"]) < CUT for q in r), len(r)))

block("40% of the meetings lost", "patience.csv", "case", "40% lost",
      (("express waves, K = 4", WAVES), ("max-consensus, repaired", "max repaired"), ("  slowed to .7 of its speed", "max repaired, slowed to 0.7"), ("  slowed to .6 of its speed", "max repaired, slowed to 0.6")))
block("One robot at half speed for good; teams in working order before", "trouble.csv", "event", "one robot at half speed for good, chain",
      (("express waves, K = 4, with self-test", WAVES + ", self-test"), ("max-consensus, repaired, its best trim", "max repaired, trim used up"), ("  slowed to .7 of its speed", "max repaired, trim used up, slowed to 0.7")))
