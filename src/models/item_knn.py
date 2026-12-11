"""Exact support-filtered co-listening cosine in bounded sparse row blocks."""

from dataclasses import dataclass

import numpy as np
from scipy import sparse

from src.models.bundle import feature
from src.models.contracts import known_user


def _largest(indices, values, n):
    if len(indices) > n:
        cut = np.partition(values, len(values) - n)[len(values) - n]
        above = np.flatnonzero(values > cut)
        ties = np.flatnonzero(values == cut)
        tied = ties[np.argsort(indices[ties])[:n - len(above)]]
        keep = np.concatenate((above, tied))
        indices, values = indices[keep], values[keep]
    order = np.argsort(indices)
    return indices[order], values[order]


def neighbor_graph(counts, minimum, shared, k, working_rows, shrink):
    if min(minimum, shared, k, working_rows) < 1 or shrink < 0:
        raise ValueError("Neighbor settings must be positive with nonnegative shrinkage")
    support = np.bincount(counts.indices, minlength=counts.shape[1])
    catalog = np.flatnonzero(support >= minimum).astype(np.int32)
    if not len(catalog):
        return catalog, sparse.csr_matrix((0, 0), dtype=np.float32), 0
    binary = counts[:, catalog].T.tocsr().astype(np.int32)
    binary.data.fill(1)
    transposed = binary.T.tocsr()
    root = np.sqrt(support[catalog]).astype(np.float32)
    indptr, ids, strength = [0], [], []
    max_block = 0
    for begin in range(0, len(catalog), working_rows):
        overlaps = binary[begin:begin + working_rows] @ transposed
        max_block = max(max_block, overlaps.nnz)
        for j in range(overlaps.shape[0]):
            start, end = overlaps.indptr[j:j+2]
            index = overlaps.indices[start:end]
            common = overlaps.data[start:end]
            valid = (index != j + begin) & (common >= shared)
            index, common = index[valid], common[valid].astype(np.float32)
            values = common / (root[index] * root[j + begin])
            if shrink:
                values *= common / (common + shrink)
            retained, scored = _largest(index, values, k)
            ids.append(retained)
            strength.append(scored)
            indptr.append(indptr[-1] + len(retained))
    graph = sparse.csr_matrix(
        (np.concatenate(strength), np.concatenate(ids), np.asarray(indptr, dtype=np.int32)),
        shape=(len(catalog), len(catalog)),
    )
    return catalog, graph, max_block


def truncate_graph(graph, k):
    indptr = [0]
    indices, weights = [], []
    for start, end in zip(graph.indptr[:-1], graph.indptr[1:], strict=True):
        idx, val = _largest(graph.indices[start:end], graph.data[start:end], k)
        indices.append(idx)
        weights.append(val)
        indptr.append(indptr[-1] + len(idx))
    if not indices:
        return graph.copy()
    return sparse.csr_matrix((np.concatenate(weights), np.concatenate(indices), indptr), shape=graph.shape)


@dataclass
class ItemKNN:
    catalog: np.ndarray
    graph: sparse.csr_matrix
    histories: sparse.csr_matrix
    size: int

    def __post_init__(self):
        self.graph.check_format(full_check=True)
        n = len(self.catalog)
        if (self.graph.shape != (n, n) or not self.graph.has_canonical_format or self.histories.shape[1] != n
                or np.any(self.catalog < 0) or np.any(self.catalog >= self.size)
                or np.any(self.catalog[1:] <= self.catalog[:-1])):
            raise ValueError("Item-KNN graph and catalog are not aligned")

    def score(self, user):
        if not known_user(user, self.histories.shape[0]):
            return None
        signal = self.histories.getrow(user) @ self.graph
        if not signal.nnz:
            return None
        scores = np.full(self.size, -np.inf, dtype=np.float32)
        scores[self.catalog[signal.indices]] = signal.data
        return scores

    def save(self, path):
        np.save(path / "supported_items.npy", self.catalog, allow_pickle=False)
        sparse.save_npz(path / "neighbors.npz", self.graph)

    @classmethod
    def load(cls, path, features, manifest):
        catalog = np.load(path / "supported_items.npy", allow_pickle=False)
        histories = sparse.load_npz(feature(features, manifest, "weights", "log1p_play_counts.npz"))
        return cls(catalog, sparse.load_npz(path / "neighbors.npz"), histories[:, catalog], histories.shape[1])


def prepare(features, manifest, configs, policy):
    counts = sparse.load_npz(feature(features, manifest, "interactions", "play_counts.npz"))
    history = sparse.load_npz(feature(features, manifest, "weights", "log1p_play_counts.npz"))
    cfg = policy["item_knn"]
    settings = configs["models"]["item_knn"]
    upper = max(cfg["neighbor_trials"])
    if upper != settings["k_neighbors"] or settings["similarity"] != "cosine":
        raise ValueError("Item-KNN bounds disagree with the model configuration")
    catalog, graph, largest = neighbor_graph(
        counts, cfg["min_item_listeners"], cfg["min_shared_listeners"],
        upper, cfg["working_rows"], settings["shrink"],
    )
    weight = history[:, catalog]

    def build(params):
        chosen = graph if params["k_neighbors"] == upper else truncate_graph(graph, params["k_neighbors"])
        return ItemKNN(catalog, chosen, weight, counts.shape[1])

    trials = [{
        "k_neighbors": k, "shrink": settings["shrink"], "similarity": "binary_user_cosine",
        "min_item_listeners": cfg["min_item_listeners"], "min_shared_listeners": cfg["min_shared_listeners"],
        "working_rows": cfg["working_rows"], "supported_items": len(catalog), "largest_block_nnz": largest,
    } for k in cfg["neighbor_trials"]]
    return build, trials
