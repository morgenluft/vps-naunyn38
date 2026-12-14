"""Gemeinsame Filter- und Deduplizierungshilfen für die 3D-Merkmalskarten (`db2`, `db5`)."""
import numpy as np

# Bit-Zähl-Tabelle für schnelle Hamming-Distanzen zwischen 32-Byte-ORB-Deskriptoren
_POPCOUNT = np.array([bin(i).count('1') for i in range(256)], dtype=np.uint8)


def in_bounds(X, ymin=-0.15, ymax=25.0, rmax=70.0):
    """Gibt eine boolesche Maske für Punkte innerhalb gültiger Höhen- und Entfernungsgrenzen zurück."""
    X = np.atleast_2d(X)
    if len(X) == 0:
        return np.zeros(0, dtype=bool)
    r = np.linalg.norm(X, axis=1)
    return (X[:, 1] >= ymin) & (X[:, 1] <= ymax) & (r <= rmax)


def dedup_features(D, X, src=None, cell=0.20, max_per_cell=6, ham_thresh=24, order=None):
    """Begrenzt räumliche Punkt-Ballungen pro Voxel und verwirft fast identische Deskriptoren.

    Args:
        D: (N, 32) uint8 ORB-Deskriptoren
        X: (N, 3) float32 3D-Koordinaten im lokalen Kartenrahmen (m)
        src: optionales (N,)-Array mit Quellbild-IDs
        cell: Voxel-Kantenlänge in Metern (<= 0 deaktiviert die Deduplizierung)
        max_per_cell: maximale Punktzahl je Voxel
        ham_thresh: Deskriptoren mit Hamming-Abstand <= ham_thresh im selben Voxel gelten als Duplikat
        order: optionale Index-Reihenfolge (z. B. nach Qualität sortiert); Standard: Eingabereihenfolge
    """
    if len(X) == 0 or cell <= 0:
        return (D, X, src) if src is not None else (D, X)

    if order is None:
        order = range(len(X))

    vox = np.floor(X / cell).astype(np.int32)
    buckets = {}
    keep = []
    for idx in order:
        key = (int(vox[idx, 0]), int(vox[idx, 1]), int(vox[idx, 2]))
        lst = buckets.get(key)
        if lst is None:
            buckets[key] = [idx]
            keep.append(idx)
            continue
        if len(lst) >= max_per_cell:
            continue
        d_cur = D[idx]
        if ham_thresh >= 0 and any(int(_POPCOUNT[np.bitwise_xor(d_cur, D[k])].sum()) <= ham_thresh for k in lst):
            continue
        lst.append(idx)
        keep.append(idx)

    k = np.array(keep, dtype=np.int64)
    if src is not None:
        return D[k], X[k], src[k]
    return D[k], X[k]
