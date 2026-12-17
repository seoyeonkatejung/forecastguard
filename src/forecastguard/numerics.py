"""Exact inventory and bounded Monte Carlo arithmetic, shared with the checked notebook."""
from __future__ import annotations
from time import perf_counter
import numpy as np
import pandas as pd

def quantile(values: np.ndarray, p: float) -> float:
    """Smallest value with empirical cumulative probability >= p, preserving duplicates."""
    ordered = np.sort(np.asarray(values))
    if len(ordered) == 0 or not 0 <= p <= 1:
        raise ValueError('Empty support or invalid quantile')
    return float(ordered[max(0, min(len(ordered) - 1, int(np.ceil(p * len(ordered))) - 1))])


def crps(values: np.ndarray, actual: float) -> float:
    """Exact empirical CRPS, including all pair terms (no finite-sample correction)."""
    values = np.asarray(values)
    return float(np.abs(values - actual).mean() - np.abs(values[:, None] - values).mean() / 2)


def cost_components(values: np.ndarray, q: int, co: float, cu: float) -> dict:
    """Exact expectations under an equally weighted support; costs are hypothetical £/unit."""
    if not np.isfinite([co, cu]).all() or min(co, cu) <= 0:
        raise ValueError('Costs must be finite and strictly positive')
    leftover = np.maximum(q - np.asarray(values), 0)
    unmet = np.maximum(np.asarray(values) - q, 0)
    cost = co * leftover + cu * unmet
    if not np.isfinite(cost).all():
        raise ValueError('Cost arithmetic overflow')
    return {'cost': float(cost.mean()), 'leftover': float(leftover.mean()), 'unmet': float(unmet.mean())}


def optimize(values: np.ndarray, co: float, cu: float) -> tuple[int, float]:
    """Exact integer newsvendor minimizer, using a stable critical ratio."""
    cost_components(values, 0, co, cu)
    scale = max(co, cu)
    alpha = (cu / scale) / (co / scale + cu / scale)
    return int(quantile(values, alpha)), alpha


def monte_carlo(values: np.ndarray, q: int, qb: int, co: float, cu: float,
                seed: int = 615, repetitions: int = 100) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Paired nested-size MC and sampled-objective optimization against exact references."""
    exact = {'optimized': cost_components(values, q, co, cu), 'benchmark': cost_components(values, qb, co, cu)}
    exact_delta = exact['benchmark']['cost'] - exact['optimized']['cost']
    candidates = np.unique(np.r_[0, values])
    estimates, optima = [], []
    for rep, child in enumerate(np.random.SeedSequence(seed).spawn(repetitions)):
        rng = np.random.Generator(np.random.PCG64(child))
        draws = rng.choice(values, size=10000, replace=True)
        for size in [100, 1000, 10000]:
            start = perf_counter()
            sample = draws[:size]
            costs = {}
            for policy, quantity in [('optimized', q), ('benchmark', qb)]:
                left, unmet = np.maximum(quantity - sample, 0), np.maximum(sample - quantity, 0)
                costs[policy] = co * left + cu * unmet
                for metric, array in [('cost', costs[policy]), ('leftover', left), ('unmet', unmet)]:
                    reference = exact[policy][metric]
                    estimates.append({'repetition': rep, 'B': size, 'policy': policy, 'metric': metric,
                        'estimate': array.mean(), 'MC_SE': array.std(ddof=1)/np.sqrt(size),
                        'exact': reference, 'error': array.mean()-reference,
                        'abs_error': abs(array.mean()-reference), 'spawn_key': list(child.spawn_key)})
            delta = costs['benchmark'] - costs['optimized']
            estimates.append({'repetition': rep, 'B': size, 'policy': 'paired_difference', 'metric': 'cost',
                'estimate': delta.mean(), 'MC_SE': delta.std(ddof=1)/np.sqrt(size),
                'exact': exact_delta, 'error': delta.mean()-exact_delta,
                'abs_error': abs(delta.mean()-exact_delta), 'spawn_key': list(child.spawn_key)})
            objectives = np.array([cost_components(sample, int(c), co, cu)['cost'] for c in candidates])
            minimum = objectives.min()
            qmc = int(candidates[np.flatnonzero(objectives <= minimum + 1e-10*max(1, abs(minimum)))[0]])
            exact_cost = cost_components(values, qmc, co, cu)['cost']
            optima.append({'repetition': rep, 'B': size, 'q_MC': qmc, 'sample_objective': float(objectives[candidates == qmc][0]),
                           'exact_cost_q_MC': exact_cost, 'regret': exact_cost-exact['optimized']['cost'],
                           'objective_count': len(candidates), 'runtime_seconds': perf_counter()-start})
    return pd.DataFrame(estimates), pd.DataFrame(optima)
