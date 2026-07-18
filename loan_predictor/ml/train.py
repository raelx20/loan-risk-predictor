import os
import pickle
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import accuracy_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from scoring import compute_asi, compute_fns, compute_crs, compute_ics, compute_lrs, compute_pps
from loan.approval import compute_decision_scores, decide_loan, compute_max_loan


MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'dataset.csv')


def compute_all_scores(row):
    asi = compute_asi(row['marks'], row['exam'], row['year'])
    fns = compute_fns(row['income'], row['family_size'], row['expenses'])
    crs = compute_crs(row['credit_score'], row['defaults'])
    ics = compute_ics(row['rank'], row['placement'])
    lrs = compute_lrs(row['existing_loans'], row['income'], row['emi'])
    pps = compute_pps(asi, ics, fns, row['attempts'])
    financial, potential = compute_decision_scores(fns, lrs, crs, asi, ics, pps)
    return asi, fns, crs, ics, lrs, pps, financial, potential


def train():
    df = pd.read_csv(DATA_PATH)

    scores = df.apply(compute_all_scores, axis=1, result_type='expand')
    scores.columns = ['asi', 'fns', 'crs', 'ics', 'lrs', 'pps', 'financial', 'potential']
    df = pd.concat([df, scores], axis=1)

    df['approved'] = df['status'].apply(lambda x: 1 if 'Approved' in str(x) else 0)
    df['max_loan_calc'] = df.apply(
        lambda r: compute_max_loan(r['income'], r['pps'], r['ics']), axis=1)

    feature_cols = ['year', 'marks', 'exam', 'attempts', 'income', 'family_size',
                    'expenses', 'credit_score', 'defaults', 'rank', 'placement',
                    'existing_loans', 'emi', 'asi', 'fns', 'crs', 'ics', 'lrs', 'pps']

    X = df[feature_cols].values
    y_approval = df['approved'].values
    y_loan = df['max_loan_calc'].values

    X_train, X_test, y_a_train, y_a_test, y_l_train, y_l_test = train_test_split(
        X, y_approval, y_loan, test_size=0.2, random_state=42)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    approval_model = LogisticRegression(max_iter=5000, random_state=42)
    approval_model.fit(X_train_scaled, y_a_train)
    acc = accuracy_score(y_a_test, approval_model.predict(X_test_scaled))
    print(f'Approval Model Accuracy: {acc:.1%}')

    loan_model = DecisionTreeRegressor(max_depth=10, random_state=42)
    loan_model.fit(X_train, y_l_train)
    mae = mean_absolute_error(y_l_test, loan_model.predict(X_test))
    print(f'Loan Amount Model MAE: {mae:,.0f}')

    os.makedirs(MODEL_DIR, exist_ok=True)
    with open(os.path.join(MODEL_DIR, 'approval_model.pkl'), 'wb') as f:
        pickle.dump({'model': approval_model, 'scaler': scaler, 'features': feature_cols}, f)
    with open(os.path.join(MODEL_DIR, 'loan_model.pkl'), 'wb') as f:
        pickle.dump({'model': loan_model, 'features': feature_cols}, f)

    print(f'Models saved to {MODEL_DIR}')
    return approval_model, loan_model


if __name__ == '__main__':
    train()
