# RPI Faculty -- Agentic Search

## Faculty search mockup

From the repository root, run the local prototype with the project dependencies installed.

```powershell
python "Front End Design/serve.py"
```

![Homepage](GIFs/home.gif)

Open [Faculty Finder](http://127.0.0.1:8000). Enter a research topic, drag to rotate, and scroll or pinch to zoom. Select a point or a name in the ranked list to see the faculty member's research details and RPI profile.

The server uses Universal Sentence Encoder and the saved K-means model in `Data/Embeddings`. If the embedding artifacts are missing, the server builds them before accepting queries. The map ranks up to 25 matches by cosine similarity across the query's three nearest clusters. A faculty point's distance from the query is `100 × (1 − similarity)`. The angular positions spread the points out, and colors indicate departments.

**Watch A Run Through Here!!** [Basic Simulation 1](https://youtu.be/7GH8oMvkTCg)
