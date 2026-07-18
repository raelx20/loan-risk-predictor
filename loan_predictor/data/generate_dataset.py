import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from scoring import compute_asi, compute_fns, compute_crs, compute_ics, compute_lrs, compute_pps
from loan.approval import compute_decision_scores, decide_loan


def generate(n=600, seed=42):
    rng = np.random.default_rng(seed)

    year = rng.integers(1, 5, n)
    marks = np.where(year == 1,
                     rng.uniform(150, 500, n),
                     rng.uniform(50, 100, n))
    exam = np.where(year == 1,
                    rng.uniform(100, 360, n),
                    rng.uniform(50, 100, n))
    attempts = rng.integers(1, 4, n)
    income = rng.lognormal(12.5, 0.8, n)
    family_size = rng.integers(1, 7, n)
    expenses = income * rng.uniform(0.3, 1.2, n)
    credit_score = np.clip(rng.normal(650, 120, n), 300, 850)
    defaults = rng.poisson(0.3, n)
    rank = rng.integers(1, 501, n)
    placement = np.clip(rng.normal(70, 15, n), 30, 98)
    existing_loans = rng.lognormal(10, 1.5, n) * (rng.random(n) > 0.3)
    emi = np.where(existing_loans > 0,
                   existing_loans * rng.uniform(0.005, 0.02, n),
                   0)

    df = pd.DataFrame({
        'year': year, 'marks': np.round(marks, 1), 'exam': np.round(exam, 1),
        'attempts': attempts, 'income': np.round(income, 0).astype(int),
        'family_size': family_size, 'expenses': np.round(expenses, 0).astype(int),
        'credit_score': np.round(credit_score, 0).astype(int),
        'defaults': defaults, 'rank': rank,
        'placement': np.round(placement, 1),
        'existing_loans': np.round(existing_loans, 0).astype(int),
        'emi': np.round(emi, 0).astype(int)
    })

    statuses = []
    for _, row in df.iterrows():
        asi = compute_asi(row['marks'], row['exam'], row['year'])
        fns = compute_fns(row['income'], row['family_size'], row['expenses'])
        crs = compute_crs(row['credit_score'], row['defaults'])
        ics = compute_ics(row['rank'], row['placement'])
        lrs = compute_lrs(row['existing_loans'], row['income'], row['emi'])
        pps = compute_pps(asi, ics, fns, row['attempts'])
        financial, potential = compute_decision_scores(fns, lrs, crs, asi, ics, pps)
        statuses.append(decide_loan(financial, potential))

    df['status'] = statuses

    approved = sum(1 for s in statuses if 'Approved' in s)
    print(f'Generated {n} records: {approved} approved, {n - approved} rejected ({approved/n:.1%} approval rate)')

    out_path = os.path.join(os.path.dirname(__file__), 'dataset.csv')
    df.to_csv(out_path, index=False)
    print(f'Saved to {out_path}')
    return df


if __name__ == '__main__':
    generate()
