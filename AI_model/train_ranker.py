import json, os
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
import joblib

DATA = os.path.join(os.path.dirname(__file__),'dataset','users_dataset.json')
MODEL_FILE = os.path.join(os.path.dirname(__file__),'model','ranking_model.joblib')

def build_features_and_labels(users, skill):
    X = []
    y = []
    for u in users:
        # create synthetic label rule:
        test_score = u.get('skill_tests', {}).get(skill, {}).get('score', 0)
        rating = u.get('rating', 0)
        sentiment = u.get('sentiment_score', 0)
        label = 1 if (rating >= 4.3 and test_score >= 80 and sentiment >= 0.7) else 0
        # features: semantic_similarity placeholder (set later), test_score_norm, rating_norm, activity_score, sentiment, experience_norm, dept_match, avail, profile_completeness
        feat = [0.0, test_score/100.0, rating/5.0, u.get('activity_score',0), sentiment, u.get('experience',0)/10.0, 0, 1, u.get('profile_completeness',0)]
        X.append(feat)
        y.append(label)
    return np.array(X), np.array(y)

def train_and_save(skill='Python'):
    users = json.load(open(DATA))
    X,y = build_features_and_labels(users, skill)
    clf = GradientBoostingClassifier(n_estimators=50)
    clf.fit(X,y)
    os.makedirs(os.path.dirname(MODEL_FILE), exist_ok=True)
    joblib.dump(clf, MODEL_FILE)
    print("Saved", MODEL_FILE)

if __name__=='__main__':
    train_and_save()
