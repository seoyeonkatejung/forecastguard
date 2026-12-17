import numpy as np
import pytest
from forecastguard.numerics import optimize,cost_components,crps,quantile,monte_carlo
from forecastguard.experiments import moving_blocks


def test_integer_optimizer_matches_exhaustive_search():
    for values in [np.array([0,2,2,5]),np.zeros(26,dtype=int),np.array([0,2])]:
        for co,cu in [(1,3),(3,1),(1,1),(1e-200,1e200)]:
            q,_=optimize(values,co,cu)
            exact=[cost_components(values,k,co,cu)['cost'] for k in range(int(values.max())+1)]
            assert q==np.argmin(exact)
    assert optimize(np.array([0,2]),1,1)[0]==0


@pytest.mark.parametrize('co,cu',[(0,1),(-1,1),(1,float('nan')),(float('inf'),1)])
def test_invalid_costs_are_rejected(co,cu):
    with pytest.raises(ValueError):
        optimize(np.array([0,2]),co,cu)


def test_known_metrics_and_quantile():
    assert crps(np.array([0,2]),1)==.5
    assert crps(np.array([3,3]),5)==2
    assert quantile(np.array([0,2,2,5]),.75)==2
    assert cost_components([0,2],1,1,3)=={'cost':2.,'leftover':.5,'unmet':.5}


def test_monte_carlo_reproduces_and_does_not_replace_exact_solution():
    values=np.array([0,2,2,5])
    first,opt=monte_carlo(values,2,1,1,1,seed=615,repetitions=2)
    second,_=monte_carlo(values,2,1,1,1,seed=615,repetitions=2)
    np.testing.assert_array_equal(first.estimate,second.estimate)
    assert (opt.regret>=-1e-8).all()
    assert set(first.B)=={100,1000,10000}


def test_moving_blocks_fixed_indices_and_constant_case():
    values=np.arange(24,dtype=float)
    a=moving_blocks(values,4,20,615)
    rng=np.random.Generator(np.random.PCG64(np.random.SeedSequence([615,902,4])))
    expected=[]
    for _ in range(20):
        starts=rng.integers(0,21,size=6)
        expected.append(np.concatenate([values[s:s+4] for s in starts]).mean())
    np.testing.assert_array_equal(a,expected)
    np.testing.assert_array_equal(moving_blocks(np.ones(24)*3,4,20,615),np.ones(20)*3)
