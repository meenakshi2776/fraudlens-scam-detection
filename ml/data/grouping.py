"""Near-duplicate grouping, so one scam campaign never spans two splits."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer

BATCH_ROWS = 1000


def near_duplicate_groups(texts: list[str], similarity: float = 0.75) -> np.ndarray:
    """Label each text with a cluster id. Texts whose character 4-gram cosine
    similarity reaches the threshold end up in the same cluster, transitively."""
    vectors = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(4, 4), min_df=2, max_features=60_000, dtype=np.float32
    ).fit_transform(texts)
    rows, cols = [], []
    for start in range(0, vectors.shape[0], BATCH_ROWS):
        similarities = (vectors[start : start + BATCH_ROWS] @ vectors.T).tocoo()
        keep = similarities.data >= similarity
        rows.append(similarities.row[keep] + start)
        cols.append(similarities.col[keep])
    rows, cols = np.concatenate(rows), np.concatenate(cols)
    graph = coo_matrix((np.ones(len(rows), dtype=np.int8), (rows, cols)), shape=(len(texts),) * 2)
    return connected_components(graph, directed=False)[1]


def group_split(
    groups: np.ndarray, labels: np.ndarray, seed: int = 42, test: float = 0.15, val: float = 0.15
) -> np.ndarray:
    """Assign whole groups to train, val or test, stratified by majority label."""
    rng = np.random.default_rng(seed)
    split = np.empty(len(groups), dtype=object)
    unique, inverse = np.unique(groups, return_inverse=True)
    majority = np.bincount(inverse, weights=labels) / np.bincount(inverse) >= 0.5
    assignment = np.empty(len(unique), dtype=object)
    for label in (False, True):
        members = rng.permutation(np.flatnonzero(majority == label))
        n_test, n_val = int(len(members) * test), int(len(members) * val)
        assignment[members[:n_test]] = "test"
        assignment[members[n_test : n_test + n_val]] = "val"
        assignment[members[n_test + n_val :]] = "train"
    split[:] = assignment[inverse]
    return split
