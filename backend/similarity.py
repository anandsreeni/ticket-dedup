import numpy as np

def cosine_sim_matrix(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """
    A: [n, d] normalized
    B: [m, d] normalized
    returns [n, m] cosine similarity
    """
    return A @ B.T

def top_match(sim_row: np.ndarray):
    """
    sim_row: similarity of one query vs all reference
    returns (best_idx, best_score)
    """
    best_idx = int(np.argmax(sim_row))
    best_score = float(sim_row[best_idx])
    return best_idx, best_score