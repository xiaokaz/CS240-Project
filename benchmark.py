"""Run from any directory. Writes CSV summaries, raw per-query records and metadata."""
import os
for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[var] = "1"
import argparse
import csv
import platform
import json
import sys
import time
from pathlib import Path
import numpy as np
from rabitq import Index, digits, synthetic, exact, top, rerank, rotation


def save(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def sweep(tag, x, queries, query_ids, cells, seeds, folder):
    # Truth uses direct float64 differences outside the timed retrieval loop.
    truth = [exact(x.astype('d'), q.astype('d')) for q in queries]
    gold = [top(t, 10) for t in truth]
    summary, traces, builds = [], [], []
    settings = [
        ("Exact", "exact", 1, 1, 0, 0, None, None),
        ("Sign", "sign", 1, 1, 0, 0, None, None),
        ("Rotate", "rot", 1, 1, 0, 0, None, None),
        ("Global", "rq", 1, 1, 0, 0, None, None),
        ("Global-50", "rq", 1, 1, 0, 50, None, None),
        ("Local-all", "rq", cells, cells, 0, 0, None, None),
        ("Local-4bit", "rq", cells, cells, 4, 0, None, None),
    ]
    for p in (1, 4, 8):
        for budget in (0, 20, 50, 100, 200):
            settings.append((f"P{p}-L{budget}", "rq", cells, p, 0, budget, None, None))
    settings += [("Q4-100", "rq", cells, 4, 4, 100, None, None)]
    for eps in (1., 1.9, 3.):
        for block in (None, 64):
            name = ("Once" if block is None else "Block") + f"-{eps:g}"
            settings.append((name, "rq", cells, 4, 0, 0, eps, block))
    for seed in seeds:
        indexes = {}
        for mode, m in [('sign', 1), ('rot', 1), ('rq', 1), ('rq', cells)]:
            tic = time.perf_counter()
            ix = Index.build(x, m, seed, mode)
            elapsed = time.perf_counter()-tic
            indexes[mode, m] = ix
            builds.append(dict(mode=mode, cells=m, seed=seed, build_ms=elapsed*1000,
                               raw=x.nbytes, index=sum(ix.storage().values()), **ix.storage()))
        # Rotate the order of configurations across trials to limit timing drift.
        order = np.random.default_rng(seed).permutation(len(settings))
        for config in order:
            name, mode, m, p, bits, budget, eps, block = settings[config]
            index = indexes.get((mode, m))
            def search(q, i):
                if index is None:
                    ds = exact(x, q)
                    return top(ds, 10), len(x), None, ds
                ids, ds, lower = index.scan(q, p, bits, seed*100000+i, eps)
                ans, reads = rerank(x, q, ids, ds, 10, budget, lower, block)
                return ans, reads, ids, ds
            for i in range(5):
                search(queries[i], i)
            for i, q in enumerate(queries):
                tic = time.perf_counter_ns()
                found, count, ids, scores = search(q, i)
                ms = (time.perf_counter_ns() - tic) / 1e6
                true_ids = gold[i]
                hits = len(set(true_ids).intersection(found))
                pool = np.arange(len(x)) if ids is None else ids
                hit_pool = np.isin(true_ids, pool).sum()
                diff = scores - truth[i][pool]
                traces.append(dict(method=name, seed=seed, qid=int(query_ids[i]),
                                   hits=hits, scanned=len(scores), covered=int(hit_pool),
                                   reads=count, ms=ms, mae=float(np.mean(abs(diff))),
                                   bias=float(diff.mean()), negative=int(np.sum(scores < 0))))
    for name, *_ in settings:
        rows = [r for r in traces if r["method"] == name]
        def avg(key):
            return float(np.mean([r[key] for r in rows]))
        lat = [r["ms"] for r in rows]
        rec = [np.mean([r["hits"] for r in rows if r["seed"] == s])/10 for s in seeds]
        summary.append(dict(method=name, recall=avg("hits")/10, sd=np.std(rec, ddof=1),
                            ceiling=avg("covered")/10, scanned=avg("scanned"), reads=avg("reads"),
                            p50=np.median(lat), p95=np.percentile(lat, 95), mean_ms=avg("ms"),
                            scan_mae=avg("mae"), scan_bias=avg("bias"), negatives=avg("negative")))
    save(folder / (tag+"_queries.csv"), traces)
    save(folder / (tag+"_builds.csv"), builds)
    save(folder / (tag+"_summary.csv"), summary)
    for s in summary:
        print("{method:13} {recall:.4f} {p50:.3f} {reads:6.1f} {scan_mae:.2f}".format(**s))


def monte_carlo(folder):
    """Hold the pair fixed (dot=0.6) and vary only the Haar rotation."""
    rng = np.random.default_rng(2026)
    stats = []
    for d in (16, 32, 64, 128):
        vals = []
        for _ in range(1000):
            p = rotation(d, rng)
            z = p[0]
            u = .6*z + .8*p[1]
            b = np.where(z >= 0, 1., -1.) / np.sqrt(d)
            vals.append((b @ u) / (b @ z))
        errors = np.array(vals)-.6
        stats.append(dict(dim=d, runs=len(vals), mean=np.mean(vals), bias=errors.mean(),
                          se=errors.std(ddof=1)/np.sqrt(len(vals)),
                          rmse=np.sqrt(np.mean(errors**2)),
                          scaled=np.sqrt(d*np.mean(errors**2))))
    save(folder/'rotations.csv', stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("my_results"))
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    env = dict(python=sys.version, numpy=np.__version__, os=platform.platform(),
               cpu=platform.processor(), threads=1, rotations=[8, 29, 71], clustering=19)
    if os.name == 'nt':
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            env["cpu"] = winreg.QueryValueEx(key, 'ProcessorNameString')[0].strip()
    (out/'environment.json').write_text(json.dumps(env, indent=2), encoding="utf8")
    x, q = digits()
    sample = np.random.default_rng(2026).choice(len(q), 300, replace=False)
    sweep("digits", x, q[sample], sample, 32, env["rotations"], out)
    x, q = synthetic()
    sweep("clusters", x, q, np.arange(len(q)), 8, env["rotations"], out)
    monte_carlo(out)
