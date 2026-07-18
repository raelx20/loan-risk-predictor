import math


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(x, hi))


def compute_asi(marks, exam, year):
    if year == 1:
        m = marks / 500
        e = exam / 360
    else:
        m = marks / 100
        e = exam / 100
    return clamp(m * 0.6 + e * 0.4)
