from sentence_transformers import SentenceTransformer, util
import json, os

MODEL = SentenceTransformer('all-MiniLM-L6-v2')
CANONICAL_FILE = os.path.join(os.path.dirname(__file__),'dataset','canonical_skills.json')
with open(CANONICAL_FILE, 'r', encoding='utf8') as f:
    CANONICAL = json.load(f)  # expect list of skill strings

# precompute embeddings
SKILL_EMBS = MODEL.encode(CANONICAL, convert_to_tensor=True)

def normalize_query_to_skills(query, threshold=0.55):
    q_emb = MODEL.encode(query, convert_to_tensor=True)
    sims = util.cos_sim(q_emb, SKILL_EMBS)[0].cpu().numpy()
    ranked = sorted([(CANONICAL[i], float(sims[i])) for i in range(len(CANONICAL))], key=lambda x: x[1], reverse=True)
    selected = [s for s,sc in ranked if sc>=threshold]
    return selected, ranked  # return list of matches and full ranking

def fallback_synonyms(query, top_k=5):
    _, ranked = normalize_query_to_skills(query, threshold=-1)
    return ranked[:top_k]
 