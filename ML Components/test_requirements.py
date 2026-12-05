
import importlib
from importlib.metadata import version, PackageNotFoundError

packages = {
    "pandas": "pandas",
    "openai": "openai",
    "beautifulsoup4": "bs4",
    "requests": "requests",
    "python-dotenv": "dotenv",
    "openai-agents": "agents",
    "scikit-learn": "sklearn",
    "matplotlib": "matplotlib",
    "plotly": "plotly",
    "sentence-transformers": "sentence_transformers",
    "tensorflow": "tensorflow",
    "tensorflow-hub": "tensorflow_hub",
    "setuptools": "setuptools",
    "numpy": "numpy",
    "joblib": "joblib",
    "tqdm": "tqdm"
}

print("DEPENDENCY CHECK\n")

failed = []

for package, module in packages.items():
    try:
        importlib.import_module(module)
        try:
            package_version = version(package)
        except PackageNotFoundError:
            package_version = "Version unavailable"

        print(f"[OK] {package}: {package_version}")

    except Exception as e:
        print(f"[FAIL] {package}: {type(e).__name__}: {e}")
        failed.append(package)

print("\n-------------------------")
print(f"Passed: {len(packages) - len(failed)}/{len(packages)}")

if failed:
    print("Failed packages:", ", ".join(failed))
else:
    print("All dependencies imported successfully!")
