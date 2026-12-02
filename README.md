# RPI Faculty -- Agentic Search

## Faculty search mockup

From the repository root, run the local prototype with the project dependencies installed.

```powershell
python "Front End Design/serve.py"
```

Open [Faculty Finder](http://127.0.0.1:8000). Enter a research topic, drag to rotate, and scroll or pinch to zoom. Select a point or a name in the ranked list to see the faculty member's research details and RPI profile.

The mockup uses the saved TF-IDF vectorizer, K-means model, and faculty data in `Data/Clustering`. It shows up to 25 cosine-ranked results from the query's predicted cluster. A faculty point's distance from the query is `100 × (1 − similarity)`. The angular positions spread the points out, and colors indicate departments.
