"""
This file contains code to perform k-menas clustering based on senctece emedding vectors (USE).
At first, will just work with the same dataset as clustering of TF-IDF vectors.
"""
from pathlib import Path
import tensorflow_hub as hub
import pandas as pd
import numpy as np

# Data Source Files
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_FILE = PROJECT_ROOT / "Data" / "faculty_docs_clustering.csv"
ALL_FACULTY_DATA = PROJECT_ROOT / "Data" / "faculty_scraped_data.csv"

# Files for persisting model and vectors
USE_EMBEDDINGS_FILE = PROJECT_ROOT / "Data" / "Embeddings" / "embedding_model.pkl" # model used to perform the embeddings 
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
    """
    @brief: instantiates embedding model, creates faculty vectors, and instantiates clustering model
    """
    global USE_EMBEDDINGS_FILE, KMEANS_MODEL
    print("Starting the setup routine...")

    # load faculty data
    df = pd.read_csv(DOCS_FILE)
    print(df.head())

    # load USE model
    USE_EMBEDDINGS_MODEL = hub.load(MODEL_URL)
    faculty_embeddings = USE_EMBEDDINGS_MODEL(df["document"].tolist()).numpy()
    np.save(FACULTY_VECS, faculty_embeddings)

if __name__ == "__main__":
    setup()


