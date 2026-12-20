"""Paired follow-up. Keep the IVF partition fixed, compare exact vs coded scans."""
import time
from benchmark import np, save, Path, argparse
from rabitq import digits, top, exact, Index, rerank


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    x, q = digits()
    ids = np.random.default_rng(2026).choice(len(q), 300, replace=False)
    gold = {i:set(top(exact(x.astype('d'), q[i].astype('d')), 10)) for i in ids}
    order = np.random.default_rng(123)
    rows = []
    for seed in (8, 29, 71):
        ix = Index.build(x, 32, seed)
        # Inverted lists are contiguous. The two methods use the same IDs and probes.
        packed = x[ix.ids]
        def flat(q):
            active = top(exact(ix.centers, q), 4)
            lists = [slice(*ix.starts[j:j+2]) for j in active]
            indices = np.concatenate([ix.ids[sl] for sl in lists])
            scores = np.concatenate([exact(packed[sl], q) for sl in lists])
            return indices[top(scores, 10, indices)], len(indices)
        def coded(q):
            pool, values, _ = ix.scan(q, 4)
            return rerank(x, q, pool, values, 10, budget=50)
        def full(q):
            return top(exact(x, q), 10), len(x)
        methods = [flat, coded, full]
        for fn in methods:
            for i in ids[:5]:
                fn(q[i])
        for i in ids:
            for j in order.permutation(3):
                fn = methods[j]
                start = time.perf_counter_ns()
                result, count = fn(q[i])
                ms = (time.perf_counter_ns()-start)/1e6
                rows.append(dict(method=fn.__name__, seed=seed, qid=i, reads=count,
                                 hits=len(gold[i].intersection(result)), ms=ms))
    save(folder/'paired_queries.csv', rows)
    agg = []
    for fn in methods:
        subset = [r for r in rows if r['method']==fn.__name__]
        times = [r['ms'] for r in subset]
        agg.append(dict(method=fn.__name__, recall=np.mean([r['hits'] for r in subset])/10,
                        reads=np.mean([r['reads'] for r in subset]), p50=np.median(times),
                        p95=np.percentile(times,95)))
    save(folder/'paired_summary.csv', agg)
    for r in agg:
        print(r)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, default=Path("my_results"))
    run(p.parse_args().out)
