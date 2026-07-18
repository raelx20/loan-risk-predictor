import math


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(x, hi))


def compute_ics(rank, placement):
    rank = max(1, min(rank, 1000))
    rank_score = 1 - (math.log(rank) / math.log(1000))
    placement_score = clamp(placement / 100)
    return clamp(rank_score * 0.7 + placement_score * 0.3)
