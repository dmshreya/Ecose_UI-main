import streamlit as st
import pandas as pd
import numpy as np
import re
import json
from rapidfuzz import process, fuzz
import os
import joblib

# --- 1. Page Configuration ---
# Set config at the very top
st.set_page_config(page_title="EcoSence | Predictor", page_icon="🌿", layout="centered")

# --- 2. Custom CSS ---
st.markdown(
    """
<style>
    body { 
        background: linear-gradient(135deg, #f8fbff 0%, #e6f0ff 100%);
        font-family: 'Segoe UI', sans-serif; 
    }
    .header { 
        display: flex; 
        justify-content: space-between; 
        align-items: center; 
        # background: linear-gradient(135deg, #004080 0%, #0078d7 100%); 
        padding: 20px 40px; 
        border-radius: 16px; 
        box-shadow: 0px 4px 12px rgba(0,0,0,0.15);
        margin-bottom: 30px;
        color: white;
    }
    .header h1 { 
        color: white; 
        margin: 0; 
        font-size: 28px;
        font-weight: bold;
    }
    .logo { 
        width: 55px; 
        height: 55px; 
        border-radius: 50%; 
    }
    
    .input-label { 
        font-size: 20px !important; 
        font-weight: bold !important; 
        color: #004080 !important; 
        margin-bottom: 10px;
    }
    .stTextInput input {
        font-size: 18px !important;
        padding: 15px !important;
        border-radius: 12px !important;
        border: 2px solid #e0e0e0 !important;
    }
    .stButton button {
        font-size: 18px !important;
        font-weight: bold;
        border-radius: 12px !important; 
        padding: 12px 30px !important;
        border: none !important;
        transition: all 0.3s ease;
    }
    /* Style for individual correction buttons (selecting word) */
    .stButton .correction-button {
        background-color: #e6f0ff;
        color: #004080;
        border: 2px solid #0078d7;
        font-size: 16px !important;
        font-weight: normal !important;
        padding: 8px 12px !important;
    }
    .stButton .correction-button:hover {
        background-color: #0078d7;
        color: white;
    }
    /* Style for 'Yes'/'Go Back' buttons */
    .stButton .confirm-button-yes {
        background-color: #e8fbe8;
        color: #008000;
        border: 2px solid #00cc44;
        font-size: 16px !important;
        font-weight: bold !important;
        padding: 8px 12px !important;
    }
    .stButton .confirm-button-yes:hover {
        background-color: #00cc44;
        color: white;
    }
    .stButton .confirm-button-back {
        background-color: #fff;
        color: #555;
        border: 2px solid #ccc;
        font-size: 16px !important;
        font-weight: normal !important;
        padding: 8px 12px !important;
    }
    .stButton .confirm-button-back:hover {
        background-color: #f0f0f0;
        border-color: #999;
    }

    /* Style for cancel/keep buttons */
    .stButton .control-button-keep {
        background-color: #e0e0e0;
        color: #333;
        border: 2px solid #999;
        font-size: 16px !important;
        font-weight: normal !important;
    }
    .stButton .control-button-keep:hover {
        background-color: #ccc;
    }
    .stButton .control-button-cancel {
        background-color: #ffe6e6;
        color: #cc0000;
        border: 2px solid #ff3333;
        font-size: 16px !important;
        font-weight: normal !important;
    }
    .stButton .control-button-cancel:hover {
        background-color: #ff3333;
        color: white;
    }
    
    .suggestions-box {
        background-color: #f8fbff;
        border-radius: 12px;
        padding: 15px 20px;
        margin: 15px 0;
        border-left: 5px solid #0078d7;
    }
    .success-box { 
        background-color: #e8fbe8; 
        border-left: 6px solid #00cc44; 
        padding: 25px; 
        border-radius: 12px;
        font-size: 18px;
        font-weight: bold;
    }
    .error-box { 
        background-color: #ffe6e6; 
        border-left: 6px solid #ff3333; 
        padding: 25px; 
        border-radius: 12px;
        font-size: 18px;
        font-weight: bold;
    }
</style>
""",
    unsafe_allow_html=True,
)

# --- Make sure spellchecker is installed: pip install pyspellchecker ---
try:
    from spellchecker import SpellChecker

    SPELLCHECKER_AVAILABLE = True
except ImportError:
    SPELLCHECKER_AVAILABLE = False

    # Define a dummy SpellChecker class if the library is not installed
    class SpellChecker:
        def __init__(self, distance=2):
            pass

        def correction(self, word):
            return word  # Just return the original word

        def word_frequency(self):  # Dummy attribute
            pass

        def update(self, words):  # Dummy method
            pass


# # --- 1. Page Configuration ---
# st.set_page_config(
#     page_title="Sustainability Predictor", page_icon="♻️", layout="centered"
# )


# --- 2. Load Assets (Simplified & Corrected Filename) ---
@st.cache_resource
def load_assets():
    # --- Use the exact filename provided by the user ---
    df_path = "Sustainable.csv"
    vocab_path = "app_vocab.json"  # Assumes you saved this from your notebook

    df = None
    vocab = None
    spell = None
    model = None

    # Load DataFrame
    try:
        df = pd.read_csv(df_path)
        print(f"Successfully loaded data from: {df_path}")
    except FileNotFoundError:
        st.error(
            f"Error: Data file not found at '{df_path}'. Make sure it's in the same folder as app.py."
        )
        return None, None, None  # Stop if data fails
    except Exception as e:
        st.error(f"Error reading CSV file '{df_path}': {e}")
        return None, None, None  # Stop if data fails

    # Load Vocabulary
    try:
        with open(vocab_path, "r") as f:
            vocab = set(json.load(f))
        st.success(f"Successfully loaded vocabulary from: {vocab_path}")
    except FileNotFoundError:
        print(
            "Warning: Vocab file not found at '{vocab_path}'. Spell check might be limited. Building vocab from data..."
        )
        # Fallback: Build vocab from DataFrame
        vocab = set()
        text_columns = [
            "Name",
            "Components Used",
            "Packaging",
        ]  # Columns to build vocab from
        for col in text_columns:
            if col in df.columns:
                for cell in df[col].fillna(""):
                    for t in re.findall(r"[a-zA-Z]+", str(cell).lower()):
                        if len(t) >= 2:
                            vocab.add(t)
        if not vocab:  # Add defaults if still empty
            vocab = {"product", "sustainable", "plastic", "bottle", "packaging"}
    except Exception as e:
        st.error(f"Error reading JSON file '{vocab_path}': {e}")
        # Continue without vocab if it fails to load

    # Initialize SpellChecker (only if library is available)
    if SPELLCHECKER_AVAILABLE:
        try:
            spell = SpellChecker(distance=2)
            # Different versions of pyspellchecker expose different APIs for
            # seeding the vocabulary. Prefer load_words, then add, then fall
            # back to a safe no-op if neither exists.
            if vocab:
                wf = getattr(spell, "word_frequency", None)
                if wf is not None and hasattr(wf, "load_words"):
                    try:
                        wf.load_words(list(vocab))
                    except Exception:
                        # load_words may fail on some implementations; try add()
                        for w in vocab:
                            try:
                                wf.add(w)
                            except Exception:
                                pass
                elif wf is not None and hasattr(wf, "add"):
                    for w in vocab:
                        try:
                            wf.add(w)
                        except Exception:
                            pass
                else:
                    # Last-resort: if word_frequency behaves like a dict-like
                    # object attempt to populate it gently.
                    try:
                        for w in vocab:
                            try:
                                wf[w] = wf.get(w, 1) if hasattr(wf, "get") else 1
                            except Exception:
                                pass
                    except Exception:
                        pass

            print("Spell checker initialized.")
        except Exception as e:
            st.error(f"Error initializing spell checker: {e}")
            spell = None  # Disable spell checking on error
    else:
        st.warning(
            "Warning: 'pyspellchecker' library not installed. Spell checking disabled. Run 'pip install pyspellchecker'"
        )
        spell = None  # Disable spell checking

    # Try to load a serialized sklearn pipeline or model if it exists
    # Look for common filenames produced by notebooks: 'pipeline.pkl', 'model.joblib', 'model.pkl'
    for candidate in ("pipeline.pkl", "model.joblib", "model.pkl", "eco_model.pkl"):
        candidate_path = os.path.join(os.getcwd(), candidate)
        if os.path.exists(candidate_path):
            try:
                model = joblib.load(candidate_path)
                st.success(f"Loaded ML model from: {candidate}")
                break
            except Exception as e:
                st.warning(f"Found model file '{candidate}' but failed to load it: {e}")

    return df, vocab, spell, model


# --- Load the data when the script runs ---
df, vocab, spell, model = load_assets()


# --- 3. Helper Functions ---


def tokenize_text(s):
    return [t for t in re.findall(r"[a-zA-Z]+", str(s).lower()) if len(t) >= 2]


@st.cache_data
def get_product_categories(_df):
    """Extract significant category-like words from product names"""
    if _df is None:
        return []

    categories = set()
    ignore_words = {
        "a",
        "an",
        "the",
        "with",
        "for",
        "in",
        "of",
        "and",
        "or",
        "new",
        "eco",
    }
    for name in _df["Name"].dropna():
        words = re.findall(r"[a-zA-Z]+", str(name).lower())
        for word in words:
            if len(word) > 3 and word not in ignore_words:
                categories.add(word)
    return list(categories)


def load_data():
    """Return a DataFrame for the app.

    Prefer the DataFrame loaded by load_assets() if available, otherwise read
    the CSV file `Sustainable_data.csv` from the current working directory.
    """
    # If load_assets already populated a global `df`, use it
    if "df" in globals() and globals().get("df") is not None:
        return globals().get("df")

    # Prefer the user's dataset path if provided
    csv_path = os.path.join(os.getcwd(), "Sustainable.csv")
    if os.path.exists(csv_path):
        try:
            return pd.read_csv(csv_path)
        except Exception as e:
            st.error(f"Failed to read dataset at '{csv_path}': {e}")
            return None

    st.error(f"Dataset not found at '{csv_path}'.")
    return None


def build_master_vocab(_df):
    """Build a master vocabulary set from textual columns in the dataframe.

    Returns a list of vocabulary words (lowercased).
    """
    vocab = set()
    if _df is None:
        return []
    text_columns = ["Name", "Components Used", "Packaging"]
    for col in text_columns:
        if col in _df.columns:
            for cell in _df[col].fillna(""):
                for t in re.findall(r"[a-zA-Z]+", str(cell).lower()):
                    if len(t) >= 2:
                        vocab.add(t)
    return sorted(vocab)


def resolve_column(df_obj, preferred_candidates):
    """Try to resolve a column name from a list of candidate names.

    Returns the actual column name present in df_obj or None if not found.
    Uses exact match (case-insensitive), underscore/space normalization, then
    a fuzzy-match fallback with a conservative score cutoff.
    """
    if df_obj is None:
        return None

    cols = list(df_obj.columns)
    # Build normalized map
    norm_map = {c.lower().strip(): c for c in cols}

    for cand in preferred_candidates:
        key = cand.lower().strip()
        if key in norm_map:
            return norm_map[key]
        # Try replacing spaces/underscores
        alt = key.replace(" ", "_")
        for c in cols:
            if c.lower().strip().replace(" ", "_") == alt:
                return c

    # Fuzzy fallback
    try:
        for cand in preferred_candidates:
            match = process.extractOne(cand, cols, scorer=fuzz.WRatio)
            if match and match[1] >= 75:
                return match[0]
    except Exception:
        pass

    return None


def get_prediction_details(user_text, best_match_row):
    """Produce a small human-readable explanation for a prediction.

    Returns: (level, alternative, match_name, reason)
    """
    if best_match_row is None:
        return "Unknown", "No alternative", "Unknown", "No match data available."

    # Use keys that may vary between datasets. Default to the common names,
    # but accept rows with different column headers.
    level = (
        best_match_row.get("Sustainability_Level")
        or best_match_row.get("Sustainability Level")
        or best_match_row.get("Sustainability_Score")
        or best_match_row.get("sustainability_level")
        or "Unknown"
    )
    alternative = (
        best_match_row.get("Sustainable_Alternative")
        or best_match_row.get("Sustainable Alternative")
        or best_match_row.get("Alternative")
        or best_match_row.get("Suggested Alternative")
        or "No alternative provided"
    )
    match_name = (
        best_match_row.get("Name")
        or best_match_row.get("Product Name")
        or best_match_row.get("product")
        or "Unknown"
    )

    # Compute a simple Jaccard-style similarity on tokens for an explanation
    utoks = set(re.findall(r"[a-zA-Z]+", str(user_text).lower()))
    target_text = " ".join(
        [
            str(best_match_row.get(c, ""))
            for c in ["Name", "Components Used", "Packaging"]
        ]
    )
    ttoks = set(re.findall(r"[a-zA-Z]+", str(target_text).lower()))
    common = sorted(utoks & ttoks)
    union = utoks | ttoks
    score = len(common) / len(union) if len(union) > 0 else 0.0
    if common:
        reason = f"Matched on words: {', '.join(common)} (similarity {score:.2f})."
    else:
        reason = f"Low token overlap with best match (similarity {score:.2f})."

    return level, alternative, match_name, reason


# --- Load data on script run ---
df = load_data()
if df is not None:
    MASTER_VOCAB = build_master_vocab(df)
    CATEGORIES = get_product_categories(df)
else:
    MASTER_VOCAB = ["plastic", "bottle", "sustainable"]
    CATEGORIES = ["bottle"]


def enhanced_spell_check(text, master_vocab_list, category_list):
    """
    Finds typos and category suggestions.
    Returns: (correction_map, category_suggestions, note)
    - correction_map: List of tuples [('original', ['sugg1', 'sugg2']), ...]
    - category_suggestions: List of strings ["'word' (did you mean: ...)", ...]
    - note: String "Auto-corrected | Category suggestions"
    """
    original_text = text.strip().lower()
    # Use regex to find all words, including those with apostrophes
    words = re.findall(r"[a-zA-Z']+", original_text)

    correction_map = []  # List of ('original', [list_of_suggestions])
    category_suggestions = []  # List of strings
    note_parts = []

    master_vocab_set = set(master_vocab_list)
    # Keep track of words we've already offered a correction for
    corrected_originals = set()

    for word in words:
        if word in master_vocab_set or len(word) < 3 or word in corrected_originals:
            continue

        # 1. Find multiple direct typo corrections
        # Use process.extract to get a few good suggestions
        suggestions = process.extract(
            word,
            master_vocab_list,
            scorer=fuzz.WRatio,
            limit=3,  # Get top 3 suggestions
            score_cutoff=80,  # Lowered cutoff to get more options
        )

        # suggestions is a list of tuples: [(match, score, index)]
        # We only want the matches, and only if they are different from the word
        valid_suggestions = [match for match, score, _ in suggestions if match != word]

        if valid_suggestions:
            # Found one or more suggestions
            correction_map.append((word, valid_suggestions))
            corrected_originals.add(word)
            if "Auto-corrected" not in note_parts:
                note_parts.append("Auto-corrected")
        else:
            # 2. No typo found, check for category hints
            category_matches = process.extract(
                word, category_list, scorer=fuzz.partial_ratio, limit=2, score_cutoff=80
            )

            cat_suggestions = []
            for cat_match, cat_score, _ in category_matches:
                if (
                    cat_match != word
                    and cat_match not in word
                    and word not in cat_match
                ):
                    cat_suggestions.append(cat_match)

            if cat_suggestions:
                unique_suggestions = list(set(cat_suggestions))
                category_suggestions.append(
                    f"'{word}' (did you mean: {', '.join(unique_suggestions)}?)"
                )
                if "Category suggestions" not in note_parts:
                    note_parts.append("Category suggestions")

    note = " | ".join(note_parts)

    # Return map of corrections, list of category hints, and note
    return correction_map, category_suggestions, note


# Auto-correcting spell-checker (non-interactive)
def validate_and_correct_input(user_text, vocab_set, spell_checker):
    txt = str(user_text).strip()
    if not txt or len(txt) < 3:
        return None, "Input is too short."

    tokens = tokenize_text(txt)
    if not tokens:
        return None, "No valid words found."

    # Check if any token is known, case-insensitively
    found = [t for t in tokens if t in vocab_set]
    if found:
        return txt, None  # Known words found, skip spell-check

    # Auto-correct logic (only if spellchecker is available)
    corrected_text = txt
    corrections_made = []
    if spell_checker:  # Check if spell object exists and is not None
        for t in tokens:
            if t not in vocab_set:
                suggestion = spell_checker.correction(t)
                # Check if suggestion is different and exists
                if suggestion and suggestion != t:
                    # Use regex to replace whole word only
                    corrected_text = re.sub(
                        r"\b" + re.escape(t) + r"\b",
                        suggestion,
                        corrected_text,
                        flags=re.IGNORECASE,
                    )
                    corrections_made.append(f"'{t}' -> '{suggestion}'")

    if corrections_made:
        correction_note = f"Auto-corrected: {', '.join(corrections_made)}."
        return corrected_text, correction_note

    # If no known words and no corrections, return original text with a note
    return corrected_text, "No known keywords found, but no corrections made."


# Similarity Search (Find best match based on text similarity)
def find_best_match(user_text, df):
    utoks = set(tokenize_text(user_text))
    if not utoks or df is None:  # Check if df is loaded
        return None  # Return None if no tokens or df not loaded

    # Clean column names by stripping whitespace
    df.columns = df.columns.str.strip()

    scores = []
    # Combine relevant text columns for matching - ENSURE THESE EXIST
    search_cols = ["Name", "Components Used", "Packaging"]
    # Check if columns exist before creating search_text
    valid_search_cols = [col for col in search_cols if col in df.columns]
    if not valid_search_cols:
        st.error("Error: Could not find required columns for similarity search.")
        return None

    df["search_text"] = df[valid_search_cols].fillna("").agg(" ".join, axis=1)

    for idx, row in df.iterrows():
        target_tokens = set(tokenize_text(row["search_text"]))
        if not target_tokens:
            continue  # Skip empty rows

        inter = len(utoks & target_tokens)
        union = len(utoks | target_tokens)
        score = inter / union if union > 0 else 0
        if score > 0:
            scores.append((idx, score))

    # Clean up temporary column
    df.drop(columns=["search_text"], inplace=True, errors="ignore")

    if not scores:
        return None

    # Find the single best match based on Jaccard score
    best_match_idx, best_score = sorted(scores, key=lambda x: -x[1])[0]

    result = df.iloc[best_match_idx].copy()
    # Clean up column values by stripping whitespace
    for col in result.index:
        if isinstance(result[col], str):
            result[col] = result[col].strip()

    return result


# --- 4. The Streamlit App UI ---

# --- Header Section ---
import streamlit as st
import pandas as pd
import re
from rapidfuzz import process, fuzz


# --- Load Dataset ---
def load_assets():
    df = pd.read_csv("Sustainable.csv")
    return df


df = load_assets()


# --- Helper Function ---
def find_best_match(user_text, df):
    choices = df["Name"].dropna().tolist()
    match, score, _ = process.extractOne(user_text, choices, scorer=fuzz.partial_ratio)
    if score > 60:
        return df[df["Name"] == match].iloc[0]
    else:
        return None


# --- Streamlit Setup ---
# Duplicate page config removed: the page is already configured earlier in this file.
# st.set_page_config(page_title="EcoSense | Sustainability Predictor", layout="wide")

# --- Background and Styling ---
st.markdown(
    """
<style>
body {
    background: linear-gradient(135deg, #cce7ff, #ffffff);
}
.header {
    font-size: 36px;
    font-weight: bold;
    color: #004b84;
    text-align: left;
    padding-top: 10px;
}
.main-box {
    background-color: #f8fcff;
    border-radius: 20px;
    padding: 25px;
    box-shadow: 0px 4px 10px rgba(0,0,0,0.1);
}
.success-box, .error-box, .medium-box {
    padding: 15px;
    border-radius: 10px;
    font-size: 18px;
    margin-bottom: 10px;
}
.success-box {background-color: #d4f8d4; color: #006b00;}
.error-box {background-color: #ffe0e0; color: #a80000;}
.medium-box {background-color: #fff7d4; color: #8a6d00;}
/* Dropdown styling */
input[type=text], select, textarea {
    font-size: 18px !important;
    padding: 10px !important;
    border-radius: 10px !important;
    border: 2px solid #0091ff50 !important;
}
datalist {
    max-height: 200px;
    overflow-y: auto;
}
</style>
""",
    unsafe_allow_html=True,
)

# --- Header ---
col1, col2 = st.columns([8, 1])
with col1:
    st.markdown(
        '<div class="header">🌿 EcoSense | Sustainability Predictor</div>',
        unsafe_allow_html=True,
    )
with col2:
    st.image("https://cdn-icons-png.flaticon.com/512/4205/4205906.png", width=70)

st.markdown(
    "Enter a product description to predict its sustainability level based on our dataset."
)

# --- Initialize States ---
if "category" not in st.session_state:
    st.session_state.category = "All"

# --- Main Content Box ---
st.markdown('<div class="main-box">', unsafe_allow_html=True)

# --- Category Buttons ---
st.markdown("### 🏷️ Select Category")
# Build category selector from the dataframe if available so users can pick a category
# First try to resolve a reasonable category column name (handles variations)
cat_candidates = [
    "Category",
    "category",
    "Categories",
    "Product Category",
    "product_category",
    "Category Name",
]
cat_col = resolve_column(df, cat_candidates)
if cat_col:
    # Collect distinct values safely and build normalized canonical keys
    raw_vals = [str(x).strip() for x in df[cat_col].dropna().unique()]

    import re
    from collections import defaultdict

    # Normalization helper: lowercase, remove punctuation, drop filler words,
    # singularize simple plurals on the last token, and collapse spaces.
    FILLER_WORDS = {
        "items",
        "item",
        "products",
        "product",
        "products.",
        "products,",
        "product,",
    }

    def normalize_cat(s: str) -> str:
        if s is None:
            return ""
        s = str(s).lower().strip()
        # remove punctuation
        s = re.sub(r"[^a-z0-9\s]", " ", s)
        # remove filler words
        parts = [p for p in s.split() if p and p not in FILLER_WORDS]
        if not parts:
            parts = s.split()
        # singularize last token if it ends with 's' but not 'ss'
        if parts:
            last = parts[-1]
            if last.endswith("s") and not last.endswith("ss") and len(last) > 3:
                parts[-1] = last[:-1]
        s = " ".join(parts)
        s = re.sub(r"\s+", " ", s).strip()
        return s

    norm_to_raws = defaultdict(list)
    for v in raw_vals:
        n = normalize_cat(v)
        norm_to_raws[n].append(v)

    # Build human-friendly display labels from normalized keys
    available_norms = sorted([n for n in norm_to_raws.keys() if n])
    norm_to_label = {n: n.replace("_", " ").title() for n in available_norms}
    available_categories = ["All"] + [norm_to_label[n] for n in available_norms]
    label_to_norm = {norm_to_label[n]: n for n in available_norms}
else:
    # Fallback to a sensible default list if no category-like column exists
    available_categories = [
        "All",
        "Appliances",
        "Cosmetics",
        "Furniture",
        "Food Items",
        "Daily Use Products",
        "Electronics",
    ]


# Category selector (horizontal): render categories in a single horizontal row
# Use a radio with horizontal layout to keep the UI tidy and avoid wrapped buttons
sel_index = 0
try:
    if st.session_state.category in available_categories:
        sel_index = available_categories.index(st.session_state.category)
except Exception:
    sel_index = 0

selected_category = st.radio(
    "Choose Category",
    options=available_categories,
    index=sel_index,
    horizontal=True,
    key="category_radio",
)

# Keep session_state.category for compatibility, but use the radio value
# directly for filtering to avoid subtle synchronization/rerun bugs.
try:
    st.session_state["category"] = selected_category
except Exception:
    pass

st.markdown("---")
st.markdown(f"**Current Category:** {st.session_state.category}")

# --- Filter Dataset ---
if (selected_category and selected_category != "All") and cat_col:
    # Normalize category strings in the dataframe using the same normalize function
    cat_series_norm = df[cat_col].astype(str).apply(normalize_cat)
    # Use the radio-selected label (more reliable than reading session_state elsewhere)
    sel_label = str(selected_category).strip()
    # Map display label back to normalized key (fall back to normalizing the label)
    sel_norm = label_to_norm.get(sel_label, normalize_cat(sel_label))

    # If exact normalized key exists in data, use it; otherwise fuzzy-match against norms
    norm_values = sorted(set(cat_series_norm.dropna().unique()))
    matched_norm = None
    if sel_norm in norm_values:
        matched_norm = sel_norm
    else:
        try:
            match = process.extractOne(sel_norm, norm_values, scorer=fuzz.WRatio)
            if match:
                matched, score, _ = match
                try:
                    score = float(score)
                except Exception:
                    score = 0.0
                if score >= 60:
                    matched_norm = matched
        except Exception:
            matched_norm = None

    if matched_norm:
        filtered_df = df[cat_series_norm == matched_norm]
    else:
        filtered_df = df[cat_series_norm == sel_norm]
else:
    filtered_df = df.copy()


product_names = filtered_df["Name"].dropna().unique().tolist()

# Product Selection Section
st.markdown("### 🔍 Select a Product")
user_input = st.selectbox(
    "Choose a product from the list below",
    options=[""] + product_names,  # Add empty option as first choice
    format_func=lambda x: "Select a product..." if x == "" else x,
    key="product_input",
)
# if product_names:
#     st.caption(f"Found {len(product_names)} products in {st.session_state.category} category")

# --- Predict Button ---
if st.button("🔎 Predict Sustainability", use_container_width=True):
    if not user_input:  # Check if empty string or None
        st.warning("⚠️ Please enter or select a product first.")
    else:
        search_text = user_input.strip()
        best_match = find_best_match(search_text, df)
        if best_match is not None:
            name = best_match["Name"]
            level = str(best_match["Sustainability_Level "]).strip().lower()
            score = float(best_match["Sustainability_Score"])
            alt = best_match["Sustainable_Alternative"]

            st.markdown("---")
            st.subheader(f"**Matched Product:** {name}")

            # Color-coded results based on both level and score
            if level in ["very high", "high"] or score >= 80:
                st.markdown(
                    '<div class="success-box">🟢 This product is highly sustainable!</div>',
                    unsafe_allow_html=True,
                )
                st.progress(score / 100)
                st.success(f"Eco Score: {score}% (High)")
            elif level == "medium" or (score >= 55 and score < 80):
                st.markdown(
                    '<div class="medium-box">🟡 This product has moderate sustainability.</div>',
                    unsafe_allow_html=True,
                )
                st.progress(score / 100)
                st.warning(f"Eco Score: {score}% (Medium)")
            else:
                st.markdown(
                    '<div class="error-box">🔴 This product has low sustainability.</div>',
                    unsafe_allow_html=True,
                )
                st.progress(score / 100)
                st.error(f"Eco Score: {score}% (Low)")

            if pd.notna(alt) and str(alt).strip().lower() not in ["nan", "none", ""]:
                st.markdown("---")
                st.subheader("💡 Suggested Sustainable Alternative:")
                st.info(f"{alt}")
        else:
            st.error("❌ No similar product found. Try another name.")

st.markdown("</div>", unsafe_allow_html=True)
st.markdown(
    "<center style='color:#555;'>🌍 Choose Green, Live Clean 🌱</center>",
    unsafe_allow_html=True,
)


# --- Refresh Button ---
if st.button("🔄 Start Over", key="refresh", use_container_width=True):
    st.session_state.run_prediction = False
    st.session_state.skip_suggestions = False
    st.session_state.word_to_correct = None
    # --- FIX: Use temp state var ---
    st.session_state.new_text = "a plastc botle"  # Reset to default
    st.rerun()
