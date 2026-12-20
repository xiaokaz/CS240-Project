"""Save actual indexed digit IDs for the printed walkthrough."""
from pathlib import Path
import json
from rabitq import Index, digits, top, exact, rerank

x, queries = digits()
q = queries[203]
ix = Index.build(x, 32, 8)
record = dict(query=203, gold=top(exact(x, q), 10).tolist())
for p in (1, 4):
    ids, scores, _ = ix.scan(q, p)
    record[f'pool{p}'] = len(ids)
    record[f'covered{p}'] = len(set(ids).intersection(record['gold']))
    for n in (0, 50):
        ans, _ = rerank(x, q, ids, scores, 10, n)
        record[f'P{p}-L{n}'] = ans.tolist()
print(record)
Path(__file__).with_name('results').joinpath('example.json').write_text(json.dumps(record, indent=2))
