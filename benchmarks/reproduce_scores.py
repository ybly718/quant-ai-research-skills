#!/usr/bin/env python3
"""Recompute historical score arithmetic from the immutable first judgments."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import statistics

ROOT = Path(__file__).resolve().parent / 'v1'
COMPLETE = ('baseline', 'full', 'no-orchestrator', 'kdense-chain', 'orchestra-chain')


def read(path):
    return json.loads(path.read_text())


def percentile(values, probability):
    values = sorted(values)
    position = (len(values) - 1) * probability
    lo, hi = math.floor(position), math.ceil(position)
    return values[lo] + (values[hi] - values[lo]) * (position - lo)


def reproduce(root=ROOT):
    root = Path(root)
    for relative, expected in read(root / 'provenance.json')['sha256'].items():
        actual = hashlib.sha256((root / relative).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError('Frozen data hash changed: ' + relative)
    views = read(root / 'views.json')
    lookup = {row['view_id']: row for row in views}
    if len(lookup) != len(views):
        raise ValueError('Duplicate view identity')
    papers = sorted({row['paper'] for row in views})
    groups = {row['id']: row for row in read(root / 'rubric.json')['groups']}
    judgments = {}
    item_count = 0
    for judge in ['J1', 'J2']:
        for paper in papers:
            document = read(root / 'scores' / judge / (paper + '.json'))
            wanted = {row['view_id'] for row in views if row['paper'] == paper}
            seen = set()
            if document['judge'] != judge or document['paper'] != paper:
                raise ValueError('Wrong judge or paper identity')
            for item in document['items']:
                vid = item['view_id']
                if vid not in wanted or vid in seen:
                    raise ValueError('Unexpected or duplicated score: ' + vid)
                seen.add(vid)
                group = lookup[vid]['group']
                expected_ids = {row['id'] for row in groups[group]['items']}
                values = item['item_scores']
                if item['group'] != group or set(values) != expected_ids:
                    raise ValueError('Wrong scoring scope: ' + vid)
                if any(type(value) is not int or not 0 <= value <= 4 for value in values.values()):
                    raise ValueError('Score outside integer 0..4: ' + vid)
                judgments[(judge, vid)] = sum(values.values())
                item_count += len(values)
            if seen != wanted:
                raise ValueError('Incomplete first score coverage: ' + judge + '/' + paper)
    points, stage_values = {}, {}
    for row in views:
        vid, condition, paper, group = [row[k] for k in ('view_id', 'condition', 'paper', 'group')]
        raw = (judgments[('J1', vid)] + judgments[('J2', vid)]) / 2
        key = (condition, paper)
        stages = points.setdefault(key, {})
        if group in stages:
            raise ValueError('Duplicate condition/paper/stage')
        stages[group] = raw
        stage_values.setdefault(condition, {}).setdefault(group, []).append(raw * 100 / groups[group]['max_points'])
    conditions = {}
    for condition in sorted({row['condition'] for row in views}):
        by_paper = {}
        for paper in papers:
            stages = points[(condition, paper)]
            expected_groups = set(groups) if condition in COMPLETE else {condition.removesuffix('-only')}
            if set(stages) != expected_groups:
                raise ValueError('Missing or extra stages: ' + condition + '/' + paper)
            maximum = sum(groups[group]['max_points'] for group in stages)
            by_paper[paper] = sum(stages.values()) * 100 / maximum
        conditions[condition] = {'normalized_by_paper': by_paper,
                                 'normalized_mean': statistics.mean(by_paper.values()),
                                 'stage_means': {g: statistics.mean(v) for g, v in stage_values[condition].items()}}
    comparisons = {}
    for other in COMPLETE:
        if other == 'full':
            continue
        differences = {paper: conditions['full']['normalized_by_paper'][paper] - conditions[other]['normalized_by_paper'][paper] for paper in papers}
        values = list(differences.values())
        rng = random.Random(20261212)
        boot = [statistics.mean(rng.choices(values, k=len(values))) for _ in range(10000)]
        comparisons['full-minus-' + other + ':overall'] = {
            'paper_differences': differences, 'mean_difference': statistics.mean(values),
            'wins': sum(value > 0 for value in values), 'ties': sum(value == 0 for value in values),
            'losses': sum(value < 0 for value in values),
            'bootstrap_percentile_95': [percentile(boot, .025), percentile(boot, .975)]}
    return {'papers': len(papers), 'anonymous_views': len(views), 'view_ratings': len(judgments),
            'item_ratings': item_count, 'conditions': conditions, 'comparisons': comparisons,
            'scope': 'Arithmetic reproduction of historical first scores, not a new content judgment or workflow run.'}


def check(result, root=ROOT):
    expected = read(Path(root) / 'aggregate.json')
    for name, values in result['conditions'].items():
        reference = expected['conditions'][name]
        for paper, value in values['normalized_by_paper'].items():
            if not math.isclose(value, reference['normalized_by_paper'][paper], rel_tol=0, abs_tol=1e-9):
                raise ValueError('Per-paper total differs: ' + name + '/' + paper)
        if not math.isclose(values['normalized_mean'], reference['normalized_mean'], rel_tol=0, abs_tol=1e-9):
            raise ValueError('Condition mean differs: ' + name)
    for name, values in result['comparisons'].items():
        reference = expected['comparisons'][name]
        for key in ['mean_difference', 'wins', 'ties', 'losses', 'bootstrap_percentile_95']:
            if values[key] != reference[key]:
                raise ValueError('Paired statistic differs: ' + name + '/' + key)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = reproduce(args.input)
    if args.check:
        check(result, args.input)
    print(json.dumps(result, ensure_ascii=False, indent=2))
