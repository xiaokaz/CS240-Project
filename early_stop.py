"""Optdigits only. Compare exact reranking inside identical RaBitQ pools."""
import csv
import heapq
import os
from pathlib import Path
import sys
from time import perf_counter_ns
for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "RaBitQ"))
from rabitq import Index, digits, exact, top


def early_topk(x, q, candidates, order, k=10):
    """Integer inputs. Keep the worst (distance, original ID) at the root."""
    heap = []
    terms = 0
    for i in candidates:
        bound = -heap[0][0] if len(heap) == k else float("inf")
        total = 0
        row = x[i]
        for j in order:
            delta = row[j] - q[j]
            total += delta * delta
            terms += 1
            if total > bound:  # equality may win on ID, so continue
                break
        else:  # all coordinates evaluated
            item = (-total, -i)
            if len(heap) < k:
                heapq.heappush(heap, item)
            elif item > heap[0]:
                heapq.heapreplace(heap, item)
    return [-i for _, i in sorted(heap, reverse=True)], terms


def write(name, data):
    with (HERE / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def main():
    x, queries = digits()
    assert np.array_equal(x, x.astype(int)) and np.array_equal(queries, queries.astype(int))
    # Python integers make partial sums independent of the summation order.
    records = x.astype(int).tolist()
    query_rows = queries.astype(int).tolist()
    natural = list(range(x.shape[1]))
    variance = np.argsort(-x.astype(float).var(axis=0), kind="stable").tolist()
    sample = np.random.default_rng(2026).choice(len(queries), 300, replace=False)
    gold = {i: set(top(exact(x.astype(float), queries[i].astype(float)), 10)) for i in sample}
    rng = np.random.default_rng(312)
    rows = []
    for seed in (8, 29, 71):
        index = Index.build(x, 32, seed)
        for idx in sample:
            q = queries[idx]
            ids, scores, _ = index.scan(q, 4)
            for name, length in (("L50", 50), ("all4", len(ids))):
                # For L50 take the established shortlist. For all4 move only
                # the ten smallest estimates to the front, no global sort.
                n = 50 if name == "L50" else 10
                front = top(scores, n, ids)
                mask = np.zeros(len(ids), dtype=bool)
                mask[front] = True
                pool = ids[mask] if name == "L50" else ids
                priority = ids[front] if name == "L50" else np.r_[ids[front], ids[~mask]]
                original, first = pool.tolist(), priority.tolist()
                assert len(first) == length and sorted(original) == sorted(first)
                def full():
                    result = pool[top(exact(x[pool], q), 10, pool)]
                    return result.tolist(), length * len(natural)
                variants = {
                    "numpy_full": full,
                    "plain": lambda: early_topk(records, query_rows[idx], original, natural),
                    "priority": lambda: early_topk(records, query_rows[idx], first, natural),
                    "variance": lambda: early_topk(records, query_rows[idx], original, variance),
                    "both": lambda: early_topk(records, query_rows[idx], first, variance),
                }
                ref, total = full()
                for method in rng.permutation(list(variants)):
                    run = variants[method]
                    tic = perf_counter_ns()
                    result, terms = run()
                    us = (perf_counter_ns() - tic) / 1000
                    rows.append(dict(pool=name, seed=seed, qid=idx, method=method,
                                     size=length, terms=terms, full_terms=total,
                                     same_order=int(result == ref),
                                     hits=len(gold[idx].intersection(result)), kernel_us=us))
    write("queries.csv", rows)
    summary = []
    for name in ("L50", "all4"):
        for method in variants:
            subset = [r for r in rows if r["pool"] == name and r["method"] == method]
            def values(field):
                return np.array([r[field] for r in subset])
            summary.append(dict(pool=name, method=method, runs=len(subset),
                                same_order=values("same_order").sum(),
                                recall=values("hits").mean()/10,
                                mean_terms=values("terms").mean(),
                                fraction_saved=1-values("terms").sum()/values("full_terms").sum(),
                                median_kernel_us=np.median(values("kernel_us"))))
    write("summary.csv", summary)
    print((HERE / "summary.csv").read_text())


if __name__ == "__main__":
    main()
