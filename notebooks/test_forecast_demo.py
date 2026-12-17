"""Focused known-answer and temporal-boundary checks: python -m pytest this_file.py."""
import numpy as np
import pandas as pd
import pytest
from _forecast_demo import (MODELS, cost_components, crps, eligibility, forecast,
                            monitor, optimize, select_model, support_at)


def test_exact_inventory_and_tie():
    values = np.array([0, 2, 2, 5])
    for co, cu in [(1, 3), (3, 1), (1, 1), (1e-200, 1e200)]:
        q, _ = optimize(values, co, cu)
        costs = [cost_components(values, k, co, cu)['cost'] for k in range(6)]
        assert q == int(np.argmin(costs))
    assert optimize(np.array([0, 2]), 1, 1)[0] == 0
    assert optimize(np.zeros(26), 1, 3)[0] == 0
    for co, cu in [(0, 1), (-1, 1), (np.inf, 1), (1, np.nan)]:
        with pytest.raises(ValueError):
            optimize(values, co, cu)


def test_crps_known_answers():
    assert crps(np.array([3, 3]), 5) == 2
    assert crps(np.array([0, 2]), 1) == .5
    expected = cost_components([0, 2], 1, 1, 3)
    assert expected == {'cost': 2., 'leftover': .5, 'unmet': .5}


def test_future_sales_do_not_change_forecast_or_eligibility():
    dates = pd.date_range('2009-12-07', periods=400)
    y = pd.Series(np.tile(np.arange(1, 8), 58)[:400], index=dates, dtype=float)
    origin = pd.Timestamp('2010-06-07')
    future_changed = y.copy()
    future_changed.loc[future_changed.index >= origin] = 1e9
    assert eligibility(y, origin) == eligibility(future_changed, origin) == []
    for name in ['SN7', 'ES_N_N']:
        a, b = forecast(y, origin, name), forecast(future_changed, origin, name)
        assert a['status'] == b['status'] == 'ok'
        np.testing.assert_array_equal(a['daily'], b['daily'])
    assert forecast(y, origin, 'SN7')['point'] == 28


def test_error_bank_excludes_current_and_future_errors():
    origins = pd.date_range('2010-06-07', periods=80, freq='W-MON')
    records = pd.DataFrame({'origin': origins, 'model': 'SN7', 'status': 'ok', 'error': np.arange(80)})
    origin = origins[60]
    first = support_at(records, 'SN7', origin, 10)
    records.loc[records.origin >= origin, 'error'] = -1e10
    second = support_at(records, 'SN7', origin, 10)
    np.testing.assert_array_equal(first['values'], second['values'])
    assert first['size'] == 52 and max(first['source_origins']) < origin
    assert support_at(records, 'SN7', origins[25], 10)['status'] == 'unavailable'


def test_selection_ties_and_all_fold_failure():
    rows = [{'origin': o, 'model': name, 'status': 'ok', 'error': 1.}
            for o in pd.date_range('2010-12-06', periods=26, freq='W-MON') for name in MODELS]
    data = pd.DataFrame(rows)
    assert select_model(data)[0] == 'SN7'
    data.loc[data.model.eq('SN7').idxmax(), 'status'] = 'failed'
    winner, report = select_model(data)
    assert winner == 'ES_N_N'
    assert not report.iloc[0].qualified


def test_ewma_reference_and_manual_recurrence():
    records = pd.DataFrame({'model': 'SN7', 'status': 'ok',
        'origin': pd.date_range('2010-06-07', periods=29, freq='W-MON'),
        'block': ['calibration']*26 + ['test']*3, 'error': [0.]*26 + [10., 10., 10.]})
    result, ref = monitor(records, 'SN7')
    np.testing.assert_allclose(result.ewma, [2., 3.6, 4.88])
    assert ref['H'] == 0 and result.alert.all()


def test_intake_overlap_and_hand_aggregate(tmp_path):
    from _forecast_demo import prepare
    # One identical shared row across sheets; a within-sheet repeated sale stays twice.
    def row(invoice, product, date, qty, country=' United Kingdom '):
        return {'Invoice': invoice, 'StockCode': product, 'InvoiceDate': pd.Timestamp(date),
                'Quantity': qty, 'Country': country, 'Customer ID': np.nan, 'Price': 0.}
    shared = row('20', 'A', '2010-12-01', 4)
    sale = row('10', 'A', '2009-12-01', 2)
    a = pd.DataFrame([sale, sale, row('C11', 'A', '2009-12-01', -2), shared])
    b = pd.DataFrame([shared, row('30', 'A', '2011-12-09', 5), row('31', 'POST', '2011-12-09', 1)])
    path = tmp_path / 'toy.xlsx'
    with pd.ExcelWriter(path, engine='openpyxl') as writer:
        a.to_excel(writer, sheet_name='first', index=False)
        b.to_excel(writer, sheet_name='second', index=False)
    daily, exclusions, audit = prepare(path)
    assert audit['raw_rows'] == 7 and audit['rows'] == 6
    assert audit['overlap'][0]['rows_removed'] == 1
    assert daily.units.tolist() == [4, 4, 5]
    assert exclusions.rows.sum() == 6
    # A mismatched overlapping quantity must stop intake rather than silently deduplicate.
    b.loc[0, 'Quantity'] = 99
    with pd.ExcelWriter(path, engine='openpyxl') as writer:
        a.to_excel(writer, sheet_name='first', index=False)
        b.to_excel(writer, sheet_name='second', index=False)
    with pytest.raises(ValueError, match='Nonidentical overlap'):
        prepare(path)


def test_monte_carlo_replay_and_degenerate_support():
    from _forecast_demo import monte_carlo
    values = np.array([0, 2, 2, 5])
    q, _ = optimize(values, 1, 3)
    first, opt = monte_carlo(values, q, 2, 1, 3, repetitions=2)
    second, _ = monte_carlo(values, q, 2, 1, 3, repetitions=2)
    pd.testing.assert_frame_equal(first, second)
    assert (opt.regret >= -1e-8).all()
    zeros, zero_opt = monte_carlo(np.zeros(26, dtype=int), 0, 0, 1, 3, repetitions=1)
    assert (zeros[['estimate', 'MC_SE', 'error']] == 0).all().all()
    assert (zero_opt.regret == 0).all()
