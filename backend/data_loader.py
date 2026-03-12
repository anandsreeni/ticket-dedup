import pandas as pd

def load_csv(file) -> pd.DataFrame:
    """
    file can be a path (str) or a Streamlit uploaded file object.
    """
    df = pd.read_csv(file)
    return df

'''def normalize_columns(df: pd.DataFrame, text_col: str, id_col: str) -> pd.DataFrame:
    """
    Ensures required columns exist.
    - Creates ticket_id if missing
    - Requires email column
    """
    df = df.copy()

    # -----------------------------
    # Detect / map text column
    # -----------------------------
    if text_col not in df.columns:
        for alt in ["description", "complaint", "issue", "ticket_text", "summary"]:
            if alt in df.columns:
                df[text_col] = df[alt]
                break

    if text_col not in df.columns:
        raise ValueError(
            f"CSV must contain a '{text_col}' column "
            f"(or one of: description/complaint/issue/summary)."
        )

    # -----------------------------
    # Ensure ticket_id exists
    # -----------------------------
    if id_col not in df.columns:
        df[id_col] = range(1, len(df) + 1)

    # -----------------------------
    # Require email column
    # -----------------------------
    if "email" not in df.columns:
        raise ValueError("CSV must contain an 'email' column.")

    # -----------------------------
    # Clean fields
    # -----------------------------
    df[text_col] = df[text_col].astype(str).fillna("").str.strip()
    df["email"] = df["email"].astype(str).fillna("").str.strip().str.lower()

    # Optional: basic email validation (soft check)
    invalid_emails = df["email"].str.contains("@") == False
    if invalid_emails.any():
        raise ValueError("Some rows contain invalid email addresses.")

    return df[[id_col, text_col, "email"]]'''

def normalize_columns(df: pd.DataFrame, text_col: str, id_col: str, email_col: str = "email") -> pd.DataFrame:
    df = df.copy()

    # ticket text
    if text_col not in df.columns:
        for alt in ["description", "complaint", "issue", "ticket_text", "summary"]:
            if alt in df.columns:
                df[text_col] = df[alt]
                break
    if text_col not in df.columns:
        raise ValueError(f"CSV must contain '{text_col}' (or description/complaint/issue/summary).")

    # ticket id
    if id_col not in df.columns:
        df[id_col] = range(1, len(df) + 1)

    # email (try to guess)
    if email_col not in df.columns:
        for alt in ["Email", "email_id", "mail", "gmail", "customer_email"]:
            if alt in df.columns:
                df[email_col] = df[alt]
                break

    if email_col not in df.columns:
        df[email_col] = ""  # allow empty, but you’ll see it in UI/debug

    df[text_col] = df[text_col].astype(str).fillna("").str.strip()
    df[email_col] = df[email_col].astype(str).fillna("").str.strip()

    return df[[id_col, text_col, email_col]]