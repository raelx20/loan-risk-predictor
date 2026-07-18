import os
import pickle
import numpy as np

MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')


def load_models():
    with open(os.path.join(MODEL_DIR, 'approval_model.pkl'), 'rb') as f:
        approval_data = pickle.load(f)
    with open(os.path.join(MODEL_DIR, 'loan_model.pkl'), 'rb') as f:
        loan_data = pickle.load(f)
    return approval_data, loan_data


def predict(features_dict):
    approval_data, loan_data = load_models()

    feature_cols = approval_data['features']
    X = np.array([[features_dict[f] for f in feature_cols]])

    X_scaled = approval_data['scaler'].transform(X)
    approval_prob = approval_data['model'].predict_proba(X_scaled)[0][1]
    loan_amount = loan_data['model'].predict(X)[0]

    return {
        'ml_approval_prob': round(float(approval_prob), 4),
        'ml_loan_amount': round(max(50000, min(float(loan_amount), 2000000)), 0)
    }
