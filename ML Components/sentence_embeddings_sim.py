"""Search K-means faculty clusters using Universal Sentence Encoder."""

from argparse import ArgumentParser
from pathlib import Path
from shutil import copytree, rmtree
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity

from clustering_sim import format_match_info

# Data Source Files
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_FILE = PROJECT_ROOT / "Data" / "faculty_docs_clustering.csv"
ALL_FACULTY_DATA = PROJECT_ROOT / "Data" / "faculty_scraped_data.csv"

# Files for persisting model and vectors
# TensorFlow Hub loads the encoder from a SavedModel directory at this path.
USE_EMBEDDINGS_FILE = PROJECT_ROOT / "Data" / "Embeddings" / "embedding_model.pkl"
KMEANS_MODEL_FILE = PROJECT_ROOT / "Data" / "Embeddings" / "kmeans_model.pkl" # kmeans model for embeddings operation
FACULTY_VECS = PROJECT_ROOT / "Data" / "Embeddings" / "faculty_vectors.npy" # faculty vectors
FACULTY_CLUSTERING_DATA = PROJECT_ROOT / "Data" / "Embeddings" / "faculty_clustering_data_embeddings.pkl" # faculty data with url. document, cluster_id
FACULTY_DATA = PROJECT_ROOT / "Data" / "Clustering" / "faculty_data.pkl" # all faculty data fields --> to be used for info display

# global vars
MODEL_URL = "https://tfhub.dev/google/universal-sentence-encoder/4"
USE_EMBEDDINGS_MODEL = None
KMEANS_MODEL = None
X = None
ALL_DATA = None

def setup():
    """Embed faculty documents, fit K-means, and save the trained artifacts."""
    global USE_EMBEDDINGS_MODEL, KMEANS_MODEL, X

    print("[1/5] Reading faculty documents", flush=True)
    df = pd.read_csv(DOCS_FILE)
    documents = df["document"].fillna("").tolist()

    print("[2/5] Loading Universal Sentence Encoder", flush=True)
    import tensorflow_hub as hub

    encoder_path = USE_EMBEDDINGS_FILE
    if not encoder_path.is_dir():
        encoder_path = Path(hub.resolve(MODEL_URL))
    embedding_model = hub.load(str(encoder_path))

    print(f"[3/5] Embedding {len(documents)} faculty documents", flush=True)
    faculty_embeddings = embedding_model(documents).numpy()

    kmeans = KMeans(n_clusters=10, random_state=42, n_init=10)
    print(f"[4/5] Fitting K-means with {kmeans.n_clusters} clusters", flush=True)
    df["vector_index"] = range(len(df))
    df["cluster_id"] = kmeans.fit_predict(faculty_embeddings)

    output_dir = FACULTY_VECS.parent
    print(f"[5/5] Saving the models, vectors, and cluster IDs to {output_dir}", flush=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    # Keep destination permissions when the staged artifacts are moved on Windows.
    staging = output_dir / f".staging-{uuid4().hex}"
    staging.mkdir()
    try:
        joblib.dump(kmeans, staging / KMEANS_MODEL_FILE.name)
        np.save(staging / FACULTY_VECS.name, faculty_embeddings, allow_pickle=False)
        df.to_pickle(staging / FACULTY_CLUSTERING_DATA.name)

        if encoder_path != USE_EMBEDDINGS_FILE:
            staged_encoder = staging / USE_EMBEDDINGS_FILE.name
            copytree(encoder_path, staged_encoder)
            if not USE_EMBEDDINGS_FILE.exists():
                staged_encoder.rename(USE_EMBEDDINGS_FILE)

        for destination in (KMEANS_MODEL_FILE, FACULTY_VECS, FACULTY_CLUSTERING_DATA):
            (staging / destination.name).replace(destination)
    finally:
        rmtree(staging)

    USE_EMBEDDINGS_MODEL = embedding_model
    KMEANS_MODEL = kmeans
    X = faculty_embeddings
    print("Sentence embedding setup complete.", flush=True)


def process_query(q):
    """Embed the query and predict its cluster using the saved models."""
    global USE_EMBEDDINGS_MODEL, KMEANS_MODEL

    if USE_EMBEDDINGS_MODEL is None:
        print("Loading the saved Universal Sentence Encoder...", flush=True)
        import tensorflow_hub as hub

        USE_EMBEDDINGS_MODEL = hub.load(str(USE_EMBEDDINGS_FILE))
    if KMEANS_MODEL is None:
        KMEANS_MODEL = joblib.load(KMEANS_MODEL_FILE)

    query_vector = USE_EMBEDDINGS_MODEL([q.strip()]).numpy()
    query_cluster = KMEANS_MODEL.predict(query_vector)[0]
    return query_vector, query_cluster


def rank_matches(q, limit=5):
    """Rank faculty in the predicted cluster by cosine similarity to the query."""
    global X

    if not q.strip():
        return pd.DataFrame()

    query_vector, query_cluster = process_query(q)
    if not query_vector.any():
        return pd.DataFrame()

    clustered = pd.read_pickle(FACULTY_CLUSTERING_DATA)
    matches = clustered.loc[clustered["cluster_id"] == query_cluster].copy()
    if matches.empty:
        return matches

    if X is None:
        X = np.load(FACULTY_VECS, allow_pickle=False)
    cluster_vectors = X[matches["vector_index"].to_numpy()]
    matches["similarity"] = cosine_similarity(query_vector, cluster_vectors).ravel()
    return matches.sort_values("similarity", ascending=False).head(limit).merge(
        pd.read_pickle(FACULTY_DATA), on="faculty_profile_url", how="left"
    )


def get_matches(q):
    """Print the five highest-ranked faculty matches in the terminal."""
    matches = rank_matches(q)
    if matches.empty:
        print("No faculty matches found for this query.")
        return
    print("\n\n".join(format_match_info(row) for _, row in matches.iterrows()))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--setup", action="store_true", help="Rebuild the saved artifacts and exit.")
    if parser.parse_args().setup:
        setup()
        return

    artifacts = (
        USE_EMBEDDINGS_FILE / "saved_model.pb",
        KMEANS_MODEL_FILE,
        FACULTY_VECS,
        FACULTY_CLUSTERING_DATA,
    )
    if not all(path.is_file() for path in artifacts):
        setup()

    while True:
        try:
            query = input("Enter your query: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        print("looking for best matches...")
        get_matches(query)
        print("\n================================================================")


if __name__ == "__main__":
    main()


