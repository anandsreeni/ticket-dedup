from dataclasses import dataclass

@dataclass
class AppConfig:
    sbert_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"

    # ✅ keep this (we will use it to filter clusters)
    similarity_threshold: float = 0.90
    

    # DBSCAN uses cosine DISTANCE (lower eps = stricter)
    dbscan_eps: float = 0.25
    dbscan_min_samples: int = 2

    # your CSV columns
    text_col: str = "ticket_text"
    id_col: str = "ticket_id"