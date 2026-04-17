from transformers import pipeline
import numpy as np

sentiment_pipe = pipeline("sentiment-analysis")  # default model

def compute_sentiment_score(feedback_texts):
    if not feedback_texts:
        return 0.0
    scores = []
    for t in feedback_texts:
        out = sentiment_pipe(t[:512])[0]  # safe truncation
        # map label to 0..1 (positive ~1, negative ~0)
        if out['label'].lower().startswith('neg'):
            s = 0.0
        else:
            s = out.get('score', 0.5)
        scores.append(s)
    return float(np.mean(scores))
