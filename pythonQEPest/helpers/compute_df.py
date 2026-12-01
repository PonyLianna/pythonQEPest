import math


def compute_df(x, a, b, c, o) -> float:
    z = (x - b) / c
    return a * math.exp(-math.exp(-z) - z + 1.0) + o
