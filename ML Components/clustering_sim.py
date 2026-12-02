"""
This file contains the functionality to match a query to the relevant cluster and get the top results
"""
from sklearn.feature_extraction.text import TfidfVectorizer
import pandas as pd
from pathlib import Path
from textwrap import fill, shorten
from sklearn.cluster import KMeans
import joblib
from scipy.sparse import save_npz, load_npz
from sklearn.metrics.pairwise import cosine_similarity

# Data Source Files
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_FILE = PROJECT_ROOT / "Data" / "faculty_docs_clustering.csv"
ALL_FACULTY_DATA = PROJECT_ROOT / "Data" / "faculty_scraped_data.csv"

# Files for persisting model and vectors
TFIDF_FILE = PROJECT_ROOT / "Data" / "Clustering" / "tfidf_vectorizer.pkl" # tfidf 
KMEANS_MODEL_FILE = PROJECT_ROOT / "Data" / "Clustering" / "kmeans_model.pkl" # kmeans model
FACULTY_VECS = PROJECT_ROOT / "Data" / "Clustering" / "faculty_vectors.npz" # faculty vectors
FACULTY_CLUSTERING_DATA = PROJECT_ROOT / "Data" / "Clustering" / "faculty_clustering_data.pkl" # faculty data with url. document, cluster_id
FACULTY_DATA = PROJECT_ROOT / "Data" / "Clustering" / "faculty_data.pkl" # all faculty data fields --> to be used for info display

# global vars
TF_IDF = None
KMEANS = None
X = None
ALL_DATA = None

def setup_routine():
    """
    @brief: Runs once with the same set of data. Caches relevant resources
            for clustering so repeated model training per query is unnecessary.
    """

    # Common throughout the approaches
    global TF_IDF, KMEANS

    TF_IDF = TfidfVectorizer(
        stop_words='english',
        max_features=1000
    )

    KMEANS = KMeans(
        n_clusters=10,
        random_state=42,
        n_init=10
    )

    # Read files in as data frames
    docs_df = pd.read_csv(DOCS_FILE)
    all_data_df = pd.read_csv(ALL_FACULTY_DATA)

    # Generate TF-IDF vectors for faculty
    X = TF_IDF.fit_transform(docs_df['document'])

    # Assign each faculty member their corresponding vector row
    docs_df = docs_df.reset_index(drop=True)
    docs_df['vector_index'] = range(X.shape[0])

    # Assign faculty to the appropriate clusters
    docs_df["cluster_id"] = KMEANS.fit_predict(X)

    # Sort faculty by cluster
    docs_df = docs_df.sort_values(
        by='cluster_id'
    ).reset_index(drop=True)

    # Save fitted models and vectors
    joblib.dump(TF_IDF, TFIDF_FILE)
    joblib.dump(KMEANS, KMEANS_MODEL_FILE)
    save_npz(FACULTY_VECS, X)

    # Persist faculty information
    docs_df.to_pickle(FACULTY_CLUSTERING_DATA)
    all_data_df.to_pickle(FACULTY_DATA)

    print("Setup routine complete.")


def process_query(q):
    """
    @brief: apply tf_idf to query and get cluster assignment

    @returns: vector and cluster id
    """
    # just stripping misc whitespace at end + computing query vec
    q = q.strip()
    query_vec = TF_IDF.transform([q])
    query_cluster = KMEANS.predict(query_vec)[0]
    return query_vec, query_cluster

def format_match_info(row):
    """Format one ranked faculty match for terminal display."""

    def text(column):
        value = row.get(column)
        return " ".join(str(value).split()) if pd.notna(value) else ""

    profile = text("faculty_profile_url") or text("faculty_directory_page_url")
    name = f"{text('first_name')} {text('last_name')}".strip()
    lines = [name or "Faculty match"]

    score = row.get("similarity")
    fields = (
        ("Similarity", f"{score:.3f}" if pd.notna(score) else ""),
        ("Title", text("title")),
        ("Department", text("core_department") or text("primary_department")),
        (
            "Research focus",
            text("primary_research_focus_areas").removeprefix("Primary Research Focus").strip(),
        ),
        (
            "Other focus areas",
            text("other_focus_areas").removeprefix("Other Focus Areas").strip(),
        ),
        ("Research summary", shorten(text("research_summary"), width=300, placeholder="...")),
        ("Email", text("email")),
        ("Profile", profile),
    )
    for label, value in fields:
        if value:
            prefix = f"  {label:<18} "
            line = fill(
                value,
                width=88,
                initial_indent=prefix,
                subsequent_indent=" " * len(prefix),
                break_long_words=False,
                break_on_hyphens=False,
            )
            lines.append(line)

    return "\n".join(lines)


def rank_matches(q, limit=5):
    """Return faculty records ranked by cosine similarity within the predicted cluster."""
    q = q.strip()
    if not q:
        return pd.DataFrame()

    # Load models if not yet loaded
    global TF_IDF, KMEANS, X
    if not TF_IDF:
        TF_IDF = joblib.load(TFIDF_FILE)
        print("Loaded TF_IDF.")
    if not KMEANS:
        KMEANS = joblib.load(KMEANS_MODEL_FILE)
        print("Loaded KMEANS.")
    if X is None:
        X = load_npz(FACULTY_VECS)
        print("Loaded X.")

    vec_q, cluster_q = process_query(q)
    if not vec_q.nnz:
        return pd.DataFrame()

    df_cluster = pd.read_pickle(FACULTY_CLUSTERING_DATA)

    # filter for only where it matches cluster_q
    df_cluster = df_cluster.loc[df_cluster["cluster_id"] == cluster_q]
    if df_cluster.empty:
        return df_cluster

    # cluster_vector df (think about just loading this up once or something soon)
    cluster_vecs = X[df_cluster['vector_index'].to_numpy()]

    # compute the cosine similarity + add to 
    similarities = cosine_similarity(vec_q, cluster_vecs).flatten()
    results_df = df_cluster.copy()
    results_df["similarity"] = similarities

    # Sort by similarity, highest first
    results_df = results_df.sort_values(
        by='similarity',
        ascending=False
    )

    return results_df.head(limit).merge(
        pd.read_pickle(FACULTY_DATA), on="faculty_profile_url", how="left"
    )


def get_matches(q):
    """Print the five highest-ranked faculty matches in the terminal."""
    matches = rank_matches(q)
    if matches.empty:
        print("No faculty matches found for this query.")
        return
    print("\n\n".join(format_match_info(row) for _, row in matches.iterrows()))

    
    

if __name__ == "__main__":
    #setup_routine()
    while(True):
        search = input("Enter your query: ")
        print("looking for best matches...")
        get_matches(search)
        print("\n================================================================")
    
