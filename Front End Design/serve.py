"""Run the faculty search prototype on localhost using sentence embeddings."""

import os

# Must run before scikit-learn is imported: on macOS, KMeans can freeze when
# its multi-core (OpenMP) code runs inside a web-server thread.
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from plotly.offline import get_plotlyjs

FRONTEND = Path(__file__).resolve().parent
sys.path.insert(0, str(FRONTEND.parent / "ML Components"))

from sentence_embeddings_sim import ensure_search_artifacts, load_search_artifacts, rank_matches
from visualization import build_visualization


STATIC_FILES = {
    "/": ("index.html", "text/html"),
    "/index.html": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/faculty-map.js": ("faculty-map.js", "text/javascript"),
    "/team.js": ("team.js", "text/javascript"),
}


class FacultySearchHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        request = urlsplit(self.path)
        if request.path == "/api/search":
            query = parse_qs(request.query).get("q", [""])[0].strip()
            self.send_search(query)
        elif request.path == "/plotly.min.js":
            self.respond(200, "text/javascript", self.server.plotly_source)
        elif request.path in STATIC_FILES:
            file, content_type = STATIC_FILES[request.path]
            self.respond(200, content_type, (FRONTEND / file).read_bytes())
        else:
            self.send_error(404)

    def send_search(self, query):
        if not 0 < len(query) <= 250:
            self.respond_json(400, {"error": "Enter a research query with 1 to 250 characters."})
            return

        try:
            result = build_visualization(query, rank_matches(query, limit=25))
        except FileNotFoundError as error:
            self.log_error("Clustering data unavailable: %s", error)
            self.respond_json(503, {"error": "The saved clustering data is unavailable."})
            return
        except (ValueError, ImportError, AttributeError, OSError) as error:
            self.log_error("Faculty search failed: %s", error)
            self.respond_json(500, {"error": "Faculty search could not load or process the saved data."})
            return

        self.respond_json(200, result)

    def respond_json(self, status, payload):
        self.respond(status, "application/json", json.dumps(payload).encode("utf-8"))

    def respond(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), FacultySearchHandler) as server:
        ensure_search_artifacts()
        load_search_artifacts()
        server.plotly_source = get_plotlyjs().encode("utf-8")
        print(f"Local: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
