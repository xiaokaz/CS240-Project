"""One-bit RaBitQ (Gao & Long, 2024), NumPy reference with byte lookup.
Rows are vectors. All scores are squared distances, including raw estimates.
"""
from dataclasses import dataclass
from pathlib import Path
import numpy as np

# A byte indexes eight signs in little-endian order. Padded queries end in zeros.
SIGNS = np.unpackbits(np.arange(256, dtype=np.uint8)[:, None], axis=1,
                      bitorder="little").astype(np.float32) * 2 - 1


def digits():
    root = Path(__file__).resolve().parent / "data"
    def read(ext):
        records = np.loadtxt(root / ("optdigits." + ext), delimiter=",", dtype=np.float32)
        return np.ascontiguousarray(records[:, :-1])  # drop the class label
    return read("tra"), read("tes")


def synthetic(n=2000, d=64, count=100, seed=7):
    """Same 8-cluster distribution, RNG order and scale as the pilot study."""
    rng = np.random.default_rng(seed)
    centers = rng.normal(size=(8, d)) * 3
    i, j = rng.integers(8, size=n), rng.integers(8, size=count)
    x = centers[i] + rng.normal(scale=.7, size=(n, d))
    q = centers[j] + rng.normal(scale=.7, size=(count, d))
    return x.astype('f'), q.astype('f')


def top(scores, k, ids=None):
    """Positions of k minima, sorted by (score, original ID) even at the cutoff."""
    if not 1 <= k <= len(scores):
        raise ValueError("Invalid k")
    cutoff = np.partition(scores, k - 1)[k - 1]
    better = np.flatnonzero(scores < cutoff)
    ties = np.flatnonzero(scores == cutoff)
    if ids is not None and len(ties) > k - len(better):
        ties = ties[np.argsort(ids[ties])]
    pos = np.concatenate((better, ties[:k-len(better)]))
    return pos[np.lexsort((pos if ids is None else ids[pos], scores[pos]))]


def exact(x, q):
    delta = x - q
    return np.einsum('ij,ij->i', delta, delta)


def rotation(d, seed):
    rng = np.random.default_rng(seed)
    p, r = np.linalg.qr(rng.normal(size=(d, d)))
    return p * np.where(np.diag(r) < 0, -1., 1.)


def cluster(x, count, seed, iterations=15):
    """k-means++ followed by Lloyd updates. Keep empty centroids unchanged."""
    if count == 1:
        return x.mean(axis=0, keepdims=True), np.zeros(len(x), dtype=int)
    rng = np.random.default_rng(seed)
    centers = [x[rng.integers(len(x))]]
    closest = np.full(len(x), np.inf)
    for _ in range(count-1):
        closest = np.minimum(closest, exact(x, centers[-1]))
        if closest.sum() == 0:
            break
        centers.append(x[rng.choice(len(x), p=closest / closest.sum())])
    c = np.array(centers)
    for _ in range(iterations):
        labels = (np.sum(c*c, axis=1) - 2 * (x @ c.T)).argmin(axis=1)
        for j in range(len(c)):
            rows = x[labels == j]
            if len(rows):
                c[j] = rows.mean(axis=0)
    labels = (np.sum(c*c, axis=1) - 2 * (x @ c.T)).argmin(axis=1)
    return c, labels


def quantize_query(z, bits, rng):
    """Stochastic uniform rounding, Eq. 18. Zero bits denotes float query."""
    if bits == 0:
        return z
    if not 1 <= bits <= 8:
        raise ValueError("bits must be 0..8")
    lo = z.min(axis=1, keepdims=True)
    step = (z.max(axis=1, keepdims=True) - lo) / (2**bits - 1)
    levels = (z - lo) / np.where(step == 0, 1, step)
    u = np.floor(levels + rng.random(z.shape)).clip(0, 2**bits-1).astype('uint8')
    return lo + step*u


@dataclass
class Index:
    centers: np.ndarray
    p: np.ndarray
    starts: np.ndarray
    ids: np.ndarray
    codes: np.ndarray
    radius: np.ndarray
    rho: np.ndarray
    mode: str

    @classmethod
    def build(cls, database, cells=1, seed=8, mode='rq', cluster_seed=19):
        x = np.asarray(database, dtype=np.float64)
        if (x.ndim != 2 or x.shape[1] < 2 or not np.isfinite(x).all()
                or not 1 <= cells <= len(x) or mode not in ('rq', 'sign', 'rot')):
            raise ValueError("Need finite N x D, D >= 2, valid mode and cell count")
        n, d = x.shape
        c, labels = cluster(x, cells, cluster_seed)
        ids = np.argsort(labels, kind="stable").astype('i')
        starts = np.r_[0, np.bincount(labels, minlength=len(c)).cumsum()].astype('i')
        residual = x[ids] - c[labels[ids]]
        radius = np.linalg.norm(residual, axis=1)
        p = rotation(d, seed) if mode != 'sign' else np.empty((0, 0))
        z = residual @ p if p.size else residual
        codes = np.packbits(z >= 0, axis=1, bitorder="little")
        rho = np.ones(n)
        if mode == 'rq':
            np.divide(np.abs(z).sum(axis=1), radius*np.sqrt(d),
                      out=rho, where=radius > 0)
        # At the centroid the cross term vanishes, so rho=1 is a safe sentinel.
        return cls(c.astype('f'), p.astype('f'), starts, ids, codes,
                   radius.astype('f'), rho.astype('f'), mode)

    def storage(self):
        return {key: val.nbytes for key, val in vars(self).items()
                if isinstance(val, np.ndarray)}

    def scan(self, query, probes=None, bits=0, qseed=17, epsilon=None):
        """Return original IDs, raw scores, optional probabilistic lower estimates."""
        q = np.asarray(query, dtype='f')
        m, d = self.centers.shape
        if q.shape != (d,) or not np.isfinite(q).all():
            raise ValueError("Bad query shape or values")
        probes = m if probes is None else probes
        if not 1 <= probes <= m:
            raise ValueError("Invalid probe count")
        if epsilon is not None and (bits or self.mode != 'rq' or epsilon < 0):
            raise ValueError("Use the paper bound with unquantized RaBitQ queries only")
        active = np.arange(m) if probes == m else top(exact(self.centers, q), probes)
        z = q - self.centers[active]
        scale = np.linalg.norm(z, axis=1)
        # Query radius left in z: linear scaling commutes with inner product.
        if self.p.size:
            z = z @ self.p
        if bits:
            z = quantize_query(z, bits, np.random.default_rng(qseed))
        if d % 8:
            z = np.pad(z, ((0, 0), (0, -d % 8)))
        width = self.codes.shape[1]
        lut = (z.reshape(-1, 8) @ SIGNS.T).reshape(-1, width, 256)
        rows = np.arange(width)
        chunks, estimates, bounds = [], [], []
        for j, cell in enumerate(active):
            sl = slice(*self.starts[cell:cell+2])
            r, rho = self.radius[sl], self.rho[sl]
            dot = lut[j, rows, self.codes[sl]].sum(axis=1) / np.float32(np.sqrt(d))
            scores = r*r + scale[j]**2 - 2*r*dot/rho
            chunks.append(self.ids[sl])
            estimates.append(scores)
            if epsilon is not None:
                err = np.sqrt(np.maximum(0, 1/(rho*rho)-1)/(d-1))
                bounds.append(scores - 2*r*scale[j]*epsilon*err)
        return (np.concatenate(chunks), np.concatenate(estimates),
                np.concatenate(bounds) if bounds else None)


def rerank(base, q, ids, scores, k, budget=0, lower=None, block=None):
    """Return top IDs and # raw reads. Fixed shortlist or progressive bound filter."""
    if len(ids) < k:
        raise ValueError("Probe more cells to cover at least k points")
    if lower is None:
        selected = ids[top(scores, min(len(ids), max(k, budget)), ids)]
        if not budget:
            return selected, 0
        return selected[top(exact(base[selected], q), k, selected)], len(selected)
    if block is not None and block < 1:
        raise ValueError("block must be positive")
    # Seed the threshold with k exact distances, then process candidates in
    # physical index order. The threshold never increases after an update.
    pos = top(scores, k, ids)
    best = ids[pos]
    dist = exact(base[best], q)
    reads = k
    mask = lower <= dist.max()
    mask[pos] = False
    rest = np.flatnonzero(mask)
    size = block or max(len(rest), 1)
    for start in range(0, len(rest), size):
        part = rest[start:start+size]
        batch = ids[part[lower[part] <= dist.max()]]
        if len(batch):
            reads += len(batch)
            pool = np.r_[best, batch]
            values = np.r_[dist, exact(base[batch], q)]
            keep = top(values, k, pool)
            best, dist = pool[keep], values[keep]
    return best[np.lexsort((best, dist))], reads
