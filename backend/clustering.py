import numpy as np
from sklearn.cluster import DBSCAN

def dbscan_cluster(embeddings: np.ndarray, eps: float, min_samples: int) -> np.ndarray:
    """
    Returns cluster labels for each row in embeddings.
    -1 means noise (not in any cluster)
    """
    model = DBSCAN(eps=eps, min_samples=min_samples, metric="cosine")
    labels = model.fit_predict(embeddings)
    return labels