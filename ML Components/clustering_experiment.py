from sklearn.feature_extraction.text import TfidfVectorizer
import pandas as pd
from pathlib import Path
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_FILE = PROJECT_ROOT / "Data" / "faculty_docs_clustering.csv"

def vectorize_data(df):
    tf_idf = TfidfVectorizer(stop_words='english', max_features=1000)
    X = tf_idf.fit_transform(df['document'])
    return X, tf_idf

def cluster(df, X):
    kmeans = KMeans(
        n_clusters=10,
        random_state=42,
        n_init=5
    )

    df['cluster_id'] = kmeans.fit_predict(X)
    return kmeans

def visualize(X):
    inertias = []
    silhouette_scores = []

    k_values = range(2, 11)

    for k in k_values:

        kmeans = KMeans(
            n_clusters=k,
            random_state=42,
            n_init=5
        )

        labels = kmeans.fit_predict(X)

        inertias.append(kmeans.inertia_)
        silhouette_scores.append(silhouette_score(X, labels))

    plt.plot(k_values, inertias, marker='o')
    plt.xlabel('Number of Clusters')
    plt.ylabel('Inertia')
    plt.title('Elbow Method')
    plt.show()

    plt.plot(k_values, silhouette_scores, marker='o')
    plt.xlabel('Number of Clusters')
    plt.ylabel('Silhouette Score')
    plt.title('Silhouette Analysis')
    plt.show()

def cluster_terms(tfidf, kmeans):
    terms = tfidf.get_feature_names_out()

    for cluster_num, cluster_center in enumerate(kmeans.cluster_centers_):
        top_indices = cluster_center.argsort()[-10:][::-1]
        top_terms = terms[top_indices]
        print(f"Cluster {cluster_num}:")
        print(top_terms)


if __name__ == "__main__":
    df = pd.read_csv(DOCS_FILE)
    X, tfidf = vectorize_data(df)
    kmeans = cluster(df, X)
    cluster_terms(tfidf, kmeans)

