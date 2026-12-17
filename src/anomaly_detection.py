"""
Part 2.5 - Outlier detection on customer age: Z-score vs robust methods.

Shows why a plain Z-score (|Z| > 2) can MISS an obvious bad value on a
small dataset (masking effect), and how IQR and the modified Z-score
(median + MAD) catch it.

Usage
-----
    python src/anomaly_detection.py
"""

import numpy as np
import pandas as pd

AGES = [34, 29, 31, 27, 33, 30, 150, 28, 32, 35, -3, 29, 31]


def z_score_table(values, threshold=2.0):
    x = np.asarray(values, dtype=float)
    mean = x.mean()
    sd = x.std(ddof=1)  # sample standard deviation (n - 1)
    df = pd.DataFrame({"age": x})
    df["deviation"] = x - mean
    df["deviation_sq"] = df["deviation"] ** 2
    df["z_score"] = df["deviation"] / sd
    df["outlier_z"] = df["z_score"].abs() > threshold
    return df, mean, sd


def iqr_bounds(values, k=1.5):
    q1, q3 = np.percentile(values, [25, 75])
    iqr = q3 - q1
    return q1, q3, q1 - k * iqr, q3 + k * iqr


def modified_z(values):
    x = np.asarray(values, dtype=float)
    med = np.median(x)
    mad = np.median(np.abs(x - med))
    return med, mad, 0.6745 * (x - med) / mad


def main():
    df, mean, sd = z_score_table(AGES)
    n = len(AGES)
    print(f"n = {n}, sum = {sum(AGES)}")
    print(f"mean = {mean:.2f}")
    print(f"sum of squared deviations = {df['deviation_sq'].sum():.2f}")
    print(f"sample SD (n-1) = {sd:.2f}")
    print(f"population SD (n) = {np.std(AGES):.2f}")
    print(f"max possible |Z| for n={n}: {(n - 1) / np.sqrt(n):.2f}")
    print("\n=== Z-score (|Z| > 2) ===")
    print(df.round(2).to_string(index=False))

    q1, q3, lo, hi = iqr_bounds(AGES)
    print(f"\nIQR: Q1={q1}, Q3={q3}, fences=[{lo}, {hi}]")
    print("IQR outliers:", [a for a in AGES if a < lo or a > hi])

    med, mad, mz = modified_z(AGES)
    print(f"\nModified Z: median={med}, MAD={mad}")
    for a, m in zip(AGES, mz):
        if abs(m) > 3.5:
            print(f"  age {a}: M = {m:.2f} -> outlier")

    clean = [a for a in AGES if 17 <= a <= 100]
    print(f"\nMean without invalid ages: {np.mean(clean):.2f}")


if __name__ == "__main__":
    main()
