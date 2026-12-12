"""Authored deterministic training replay and reverse stress; no market holdout."""
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parent
ordinary = [(0.006, 0.032)] * 47 + [(0.007, -0.032)] * 48
training = [(-0.12, 0.0)] * 5 + ordinary
reverse_stress = [(0.0, -0.12)] * 5 + ordinary


def returns(weight, scenarios):
    return [weight * a + (1 - weight) * b for a, b in scenarios]


def cvar95(values):
    if len(values) != 100:
        raise ValueError('Fixture requires 100 scenarios')
    return statistics.mean(sorted(-value for value in values)[-5:])


rows = []
for step in range(1001):
    weight = step / 1000
    fitted = returns(weight, training)
    rows.append({'weight_a': weight, 'weight_b': 1 - weight,
                 'train_variance': statistics.variance(fitted),
                 'training_replay_cvar95': cvar95(fitted),
                 'reverse_stress_cvar95': cvar95(returns(weight, reverse_stress))})
feasible = [row for row in rows if row['training_replay_cvar95'] <= 0.05]
baseline = min(rows, key=lambda row: row['train_variance'])
variant = min(feasible, key=lambda row: row['train_variance'])
metrics = {'evidence_level': 'authored synthetic training replay and reverse stress; not independent holdout',
           'baseline': baseline, 'cvar_cap': variant, 'grid_points': len(rows), 'feasible_points': len(feasible),
           'hypothesis_supported': all(variant[key] < baseline[key] for key in ['training_replay_cvar95', 'reverse_stress_cvar95'])}
destination = ROOT / 'results/metrics.json'
destination.parent.mkdir(exist_ok=True)
destination.write_text(json.dumps(metrics, indent=2) + '\n')
print(json.dumps(metrics, indent=2))
