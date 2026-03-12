import pandas as pd
import numpy as np

from .preprocessing import preprocess_dataframe
from .config import AppConfig
from .embedder import SBERTEmbedder
from .similarity import cosine_sim_matrix, top_match
from .clustering import dbscan_cluster
from .explainability import simple_overlap_explain

class TicketDedupPipeline:
    def __init__(self, cfg: AppConfig):
        self.cfg = cfg
        self.embedder = SBERTEmbedder(cfg.sbert_model_name)
        self.ref_df: pd.DataFrame | None = None
        self.ref_emb: np.ndarray | None = None

    def fit_reference(self, ref_df: pd.DataFrame):
        ref_df = preprocess_dataframe(ref_df, self.cfg.text_col)

        self.ref_df = ref_df.copy()
        texts = self.ref_df[self.cfg.text_col].tolist()
        self.ref_emb = self.embedder.encode(texts)


    def predict_duplicates(self, query_df: pd.DataFrame) -> pd.DataFrame:
        """
        For each query ticket:
        - find most similar reference ticket
        - mark duplicate if score >= threshold
        """
        if self.ref_df is None or self.ref_emb is None:
            raise RuntimeError("Reference dataset not trained. Call fit_reference() first.")

        q_texts = query_df[self.cfg.text_col].tolist()
        query_df = preprocess_dataframe(query_df, self.cfg.text_col)

        q_emb = self.embedder.encode(q_texts)

        sim = cosine_sim_matrix(q_emb, self.ref_emb)

        rows = []
        for i in range(len(query_df)):
            best_idx, best_score = top_match(sim[i])
            ref_id = self.ref_df.iloc[best_idx][self.cfg.id_col]
            ref_text = self.ref_df.iloc[best_idx][self.cfg.text_col]

            is_dup = best_score >= self.cfg.similarity_threshold
            explain = simple_overlap_explain(query_df.iloc[i][self.cfg.text_col], ref_text)

            rows.append({
                "query_ticket_id": query_df.iloc[i][self.cfg.id_col],
                "query_text": query_df.iloc[i][self.cfg.text_col],
                "best_match_ref_ticket_id": ref_id,
                "best_match_score": round(best_score, 4),
                "is_duplicate": bool(is_dup),
                "explainability": explain
            })

        return pd.DataFrame(rows)

    def cluster_queries(self, query_df: pd.DataFrame) -> pd.DataFrame:
        """
        Cluster uploaded/query tickets among themselves using DBSCAN.
        """
        q_texts = query_df[self.cfg.text_col].tolist()
        query_df = preprocess_dataframe(query_df, self.cfg.text_col)

        q_emb = self.embedder.encode(q_texts)
        labels = dbscan_cluster(
            q_emb,
            eps=self.cfg.dbscan_eps,
            min_samples=self.cfg.dbscan_min_samples
        )

        out = query_df.copy()
        out["cluster_id"] = labels
        return out
    def cluster_within_dataset(self, df: pd.DataFrame) -> pd.DataFrame:
    
        df = preprocess_dataframe(df, self.cfg.text_col)

        texts = df[self.cfg.text_col].tolist()
        emb = self.embedder.encode(texts)

        labels = dbscan_cluster(
            emb,
            eps=self.cfg.dbscan_eps,
            min_samples=self.cfg.dbscan_min_samples
        )

        out = df.copy()
        out["cluster_id"] = labels
        out["explainability"] = ""

        sim_threshold = self.cfg.similarity_threshold
        final_labels = labels.copy()

        for cid in set(labels):
            if cid == -1:
                continue

            idx = np.where(labels == cid)[0]
            if len(idx) < 2:
                final_labels[idx] = -1
                continue

            sub = emb[idx]
            sim = sub @ sub.T
            np.fill_diagonal(sim, -np.inf)

            has_partner = (sim >= sim_threshold).any(axis=1)

            for k, ok in enumerate(has_partner):
                if not ok:
                    final_labels[idx[k]] = -1

            remaining = np.sum(final_labels[idx] == cid)
            if remaining < 2:
                final_labels[idx] = -1
                continue

            # 🧠 Add explainability (compare to first item in cluster)
            base_idx = idx[0]
            base_text = df.iloc[base_idx][self.cfg.text_col]

            for i in idx:
                if final_labels[i] != -1:
                    compare_text = df.iloc[i][self.cfg.text_col]
                    explanation = simple_overlap_explain(base_text, compare_text)
                    out.at[i, "explainability"] = explanation

        out["cluster_id"] = final_labels
        return out
