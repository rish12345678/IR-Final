"""Counter-evidence retrieval package.

OMP_NUM_THREADS=1 avoids a macOS deadlock between the OpenMP runtimes bundled by faiss and torch
(observed as a silent hang in SentenceTransformer.encode). Set before either library is imported.
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
