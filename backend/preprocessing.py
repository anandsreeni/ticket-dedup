import re
import pandas as pd

# Simple telecom normalization dictionary
NORMALIZATION_MAP = {
    "net": "network",
    "msg": "message",
    "rechg": "recharge",
    "pls": "please",
    "asap": "as soon as possible",
    "u": "you",
}

def normalize_words(text: str) -> str:
    words = text.split()
    new_words = []

    for w in words:
        if w in NORMALIZATION_MAP:
            new_words.append(NORMALIZATION_MAP[w])
        else:
            new_words.append(w)

    return " ".join(new_words)


def clean_text(text: str) -> str:
    if pd.isna(text):
        return ""

    # lowercase
    text = text.lower()

    # remove special chars (keep letters/numbers/spaces)
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    # remove extra spaces
    text = re.sub(r"\s+", " ", text).strip()

    # telecom normalization
    text = normalize_words(text)

    return text


def preprocess_dataframe(df: pd.DataFrame, text_col: str) -> pd.DataFrame:
    df = df.copy()
    df[text_col] = df[text_col].astype(str).apply(clean_text)
    return df