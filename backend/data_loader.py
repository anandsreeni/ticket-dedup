import pandas as pd

def load_csv(file) -> pd.DataFrame:
    """
    file can be a path (str) or a Streamlit uploaded file object.
    """
    df = pd.read_csv(file)
    return df

def normalize_columns(df: pd.DataFrame, text_col: str, id_col: str) -> pd.DataFrame:
    """
    Ensures required columns exist. Creates ticket_id if missing.
    """
    df = df.copy()

    # If text_col not found, try to guess
    if text_col not in df.columns:
        # common alternatives
        for alt in ["description", "complaint", "issue", "ticket_text", "summary"]:
            if alt in df.columns:
                df[text_col] = df[alt]
                break

    if text_col not in df.columns:
        raise ValueError(
            f"CSV must contain a '{text_col}' column (or one of: description/complaint/issue/summary)."
        )

    # Ensure ticket_id exists
    if id_col not in df.columns:
        df[id_col] = range(1, len(df) + 1)

    # Basic cleanup
    df[text_col] = df[text_col].astype(str).fillna("").str.strip()

    return df[[id_col, text_col]]