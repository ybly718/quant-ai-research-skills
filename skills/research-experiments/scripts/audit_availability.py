#!/usr/bin/env python3
"""Offline check for finite feature panels. Compare filled rows to endpoint models.
An independent observation mask is a hypothesis. Numerical agreement is not proof
of a data vendor's process. Positions count rows on a common, ordered calendar.
"""
import argparse
import json
import math
from datetime import date
from pathlib import Path


def check(ok, why):
    if not ok:
        raise ValueError(why)


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def audit(data):
    check(isinstance(data, dict), 'object expected')
    dates, width, streams = (data[k] for k in ('dates', 'lookback', 'series'))
    check(isinstance(dates, list) and all(isinstance(d, str)
          and date.fromisoformat(d).isoformat() == d for d in dates)
          and sorted(set(dates)) == dates, 'expected ascending unique YYYY-MM-DD dates')
    n = len(dates)
    check(type(width) is int and 0 < width < n, 'invalid lookback')
    tol = data.get('abs_tol', 0.0)
    check(finite(tol) and tol >= 0, 'invalid absolute tolerance')
    check(isinstance(streams, list) and streams, 'series must be a nonempty list')
    seen, gaps, all_exposed, all_inactive = set(), [], set(), set()
    counts = dict(missing_rows=0, compared_cells=0, matched_cells=0,
                  distinct_from_left_rows=0, matched_right_dependent_rows=0,
                  leading_rows=0, inactive_rows=0, inactive_target_rows=0,
                  inactive_observed_rows=0, exposed_windows=0, inactive_windows=0)
    for s in streams:
        check(isinstance(s, dict), 'series object expected')
        key, x, obs, live = (s[k] for k in ('id', 'features', 'observed', 'active'))
        check(isinstance(key, str) and key.strip() and key not in seen, 'invalid or duplicate ID')
        seen.add(key)
        check(all(isinstance(v, list) and len(v) == n for v in (x, obs, live)), 'off-calendar series')
        check(all(type(a) is bool for a in obs + live), 'boolean mask required')
        check(all(isinstance(v, list) and v and len(v) == len(x[0]) and
                  all(finite(c) for c in v) for v in x), 'expected finite rectangular input')
        check(any(obs), 'no observations')
        bad, exposed = set(), set()
        for i, ok in enumerate(live):
            if not ok:
                counts['inactive_rows'] += 1
                counts['inactive_observed_rows'] += int(obs[i])
                counts['inactive_target_rows'] += int(i >= width)
                bad.update(range(max(width, i+1), min(n, i+width+1)))
        i = 0
        while i < n:
            if obs[i]:
                i += 1
                continue
            lo = i - 1
            while i < n and not obs[i]:
                i += 1
            hi = i
            mode = 'leading' if lo < 0 else ('trailing' if hi == n else 'interior')
            counts['missing_rows'] += hi-lo-1
            match, err, changed, depends = 0, 0.0, 0, 0
            if lo < 0:
                counts['leading_rows'] += hi
            else:
                for t in range(lo+1, hi):
                    reference = x[lo] if hi == n else [
                        a + ((b-a)/(hi-lo))*(t-lo) for a, b in zip(x[lo], x[hi])]
                    check(all(finite(v) for v in reference), 'interpolation overflow')
                    diffs = [abs(u-v) for u, v in zip(x[t], reference)]
                    check(all(finite(v) for v in diffs), 'difference overflow')
                    match += sum(v <= tol for v in diffs)
                    err = max(err, max(diffs))
                    away = any(abs(u-v) > tol for u, v in zip(x[t], x[lo]))
                    changed += int(away)
                    if hi < n and max(diffs) <= tol and away:
                        # On prediction day p the last input is p-1. Right endpoint hi
                        # is unknown for t+1 <= p <= hi, if t remains in the lookback.
                        exposed.update(range(max(width, t+1), min(hi, t+width)+1))
                        depends += 1
                counts['compared_cells'] += (hi-lo-1)*len(x[0])
                counts['matched_cells'] += match
                counts['distinct_from_left_rows'] += changed
                counts['matched_right_dependent_rows'] += depends
            gaps.append(dict(id=key, first=dates[lo+1], last=dates[hi-1], mode=mode,
                             left=dates[lo] if lo >= 0 else None, right=dates[hi] if hi < n else None,
                             max_error=err if lo >= 0 else None, matched_cells=match,
                             distinct_from_left_rows=changed, candidate_future_rows=depends))
        counts['exposed_windows'] += len(exposed)
        counts['inactive_windows'] += len(bad)
        all_exposed.update(exposed)
        all_inactive.update(bad)
    return dict(counts=counts, series=len(seen), abs_tol=tol, gaps=gaps,
                potential_future_dates=[dates[p] for p in sorted(all_exposed)],
                inactive_history_dates=[dates[p] for p in sorted(all_inactive)])


def demo():
    return dict(dates=['2000-01-%02d' % i for i in range(1, 7)], lookback=2,
                series=[dict(id='one', features=[[0], [1], [2], [3], [4], [4]],
                             observed=[True, True, False, False, True, False],
                             active=[True, True, True, True, False, False])])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--demo', action='store_true')
    group.add_argument('--input', type=Path)
    arg = p.parse_args()
    try:
        data = demo() if arg.demo else json.loads(arg.input.read_text(encoding='utf-8'))
        print(json.dumps(audit(data), ensure_ascii=False, allow_nan=False, indent=2))
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as ex:
        p.error(str(ex))


if __name__ == '__main__':
    main()
