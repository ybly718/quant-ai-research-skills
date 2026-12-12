#!/usr/bin/env python3
"""Offline checks for emitted training windows, ranking metrics and paired reductions."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import correlation, fmean, pstdev


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    require(type(value) in (float, int) and math.isfinite(value), 'expected a finite number')
    return float(value)


def windows(config):
    """Offsets are zero-based, horizon=1 labels the next row after the lookback."""
    width, horizon, valid, test = (config[k] for k in
                                  ('lookback', 'horizon', 'validation_start', 'test_start'))
    require(all(type(i) is int and i > 0 for i in (width, horizon, valid, test))
            and width+horizon-1 < valid < test, 'invalid window limits')
    epochs = config['starts']
    require(isinstance(epochs, list) and epochs, 'starts must list epochs')
    seen, counts, total = set(), [], 0
    for starts in epochs:
        require(isinstance(starts, list) and starts and
                all(type(i) is int and i >= 0 for i in starts), 'invalid start')
        labels = [i+width+horizon-1 for i in starts]
        seen.update(i for i in labels if i >= valid)
        counts.append({'validation': sum(valid <= i < test for i in labels),
                       'test': sum(i >= test for i in labels)})
        total += len(labels)
    return {'samples': total, 'last_legal_start': valid-width-horizon,
            'validation_uses': sum(c['validation'] for c in counts),
            'test_uses': sum(c['test'] for c in counts),
            'distinct_protected_labels': sorted(seen), 'by_epoch': counts}


def ranks(xs):
    order = sorted(range(len(xs)), key=xs.__getitem__)
    result, lo = [0.0]*len(xs), 0
    while lo < len(order):
        hi = lo+1
        while hi < len(order) and xs[order[hi]] == xs[order[lo]]:
            hi += 1
        for i in order[lo:hi]:
            result[i] = (lo+hi+1)/2
        lo = hi
    return result


def corr(x, y):
    return correlation(x, y) if len(set(x)) > 1 and len(set(y)) > 1 else None


def identity_hash(ids):
    encoded = json.dumps(sorted(ids), ensure_ascii=False, separators=(',', ':')).encode()
    return hashlib.sha256(encoded).hexdigest()


def unique(records, key):
    require(isinstance(records, list) and records, 'expected non-empty list')
    require(all(isinstance(r, dict) and isinstance(r.get(key), str) and r[key].strip()
                for r in records), 'expected nonempty string '+key)
    require(len(set(r[key] for r in records)) == len(records), 'duplicate '+key)


def daily(records, top_k):
    unique(records, 'day')
    require(type(top_k) is int and top_k > 0, 'invalid top_k')
    days = []
    for obs in records:
        rows = obs['rows']
        unique(rows, 'id')
        require(all(type(r['valid']) is bool for r in rows), 'valid must be a boolean')
        good = [r for r in rows if r['valid']]
        p = [number(r['p']) for r in good]
        y = [number(r['y']) for r in good]
        pad = [0.0]*(len(rows)-len(good))
        chosen = sorted(range(len(good)), key=lambda i: (-p[i], good[i]['id']))[:top_k]
        enough = len(chosen) == top_k
        days.append({'day': obs['day'], 'n': len(good), 'pool': len(rows),
                     'valid_ids_sha256': identity_hash([r['id'] for r in good]),
                     'pearson': corr(p, y), 'spearman': corr(ranks(p), ranks(y)),
                     'zero_padded_pearson': corr(p+pad, y+pad),
                     'positive': fmean(y[i] > 0 for i in chosen) if enough else None,
                     'nonnegative': fmean(y[i] >= 0 for i in chosen) if enough else None})
    report = {'days': days, 'scheduled': len(days), 'top_k': top_k}
    for key in ('pearson', 'spearman', 'zero_padded_pearson', 'positive', 'nonnegative'):
        vals = [d[key] for d in days if d[key] is not None]
        report[key] = {'n_days': len(vals), 'mean': fmean(vals) if vals else None}
        if key == 'pearson':
            sd = pstdev(vals) if vals else 0
            report['pearson_mean_over_population_sd'] = fmean(vals)/sd if sd else None
    return report


def reductions(rows):
    unique(rows, 'pair')
    before = [number(row['base']) for row in rows]
    after = [number(row['trial']) for row in rows]
    require(min(before) > 0 and min(after) >= 0, 'paired reductions need positive base and nonnegative trial')
    rates = [1-y/x for x, y in zip(before, after)]
    return {'pairs': len(rows), 'relative_by_pair': dict(zip([r['pair'] for r in rows], rates)),
            'mean_relative': fmean(rates), 'relative_of_means': 1-fmean(after)/fmean(before)}


def audit(data):
    require(isinstance(data, dict) and data and set(data) <= {'windows', 'ranking', 'reductions'},
            'expected windows, ranking or reductions')
    out = {}
    if 'windows' in data:
        out['windows'] = windows(data['windows'])
    if 'ranking' in data:
        q = data['ranking']
        out['ranking'] = daily(q['days'], q['top_k'])
    if 'reductions' in data:
        out['reductions'] = reductions(data['reductions'])
    return out


def demo():
    points = [([1, 2, 3, 4], [-1, 1, 3, 0]), ([4, 3, 2, 1], [-1, 1, 3, 4]),
              ([2, 2, 4, 3], [-1, 0, 3, 2])]
    days = [{'day': str(t), 'rows': [{'id': str(i), 'p': a, 'y': b, 'valid': True}
                                       for i, (a, b) in enumerate(zip(p, y))]
             + [{'id': 'missing', 'valid': False}]} for t, (p, y) in enumerate(points)]
    return {'windows': {'lookback': 3, 'horizon': 1, 'validation_start': 7, 'test_start': 9,
                        'starts': [[0, 4, 2, 6], [4, 5, 0, 1]]},
            'ranking': {'top_k': 2, 'days': days},
            'reductions': [{'pair': 'a', 'base': 1, 'trial': 0}, {'pair': 'b', 'base': 9, 'trial': 9}]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument('--input', type=Path, help='Read already collected JSON observations.')
    which.add_argument('--demo', action='store_true', help='Print a synthetic counterexample and its results.')
    parser.add_argument('--fail-on-overlap', action='store_true')
    args = parser.parse_args()
    try:
        raw = None if args.demo else args.input.read_bytes()
        data = demo() if args.demo else json.loads(raw)
        results = audit(data)
        if args.fail_on_overlap:
            require('windows' in results, '--fail-on-overlap needs windows')
        report = {'results': results, 'kind': 'synthetic_demo' if args.demo else 'input_audit'}
        if args.demo:
            report['input'] = data
        else:
            report['input_sha256'] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
        parser.error(str(exc))
    if args.fail_on_overlap and results['windows']['distinct_protected_labels']:
        raise SystemExit(3)


if __name__ == '__main__':
    main()
