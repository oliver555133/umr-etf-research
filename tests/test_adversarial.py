"""Boundary cases and financial invariants, independent of private strategy data."""
from pathlib import Path
import json
import shutil
import tempfile
import unittest
from unittest.mock import patch
import hashlib
import numpy as np
import pandas as pd
from umr_v1.bundled import example_paths
from umr_v1.data import load_data
from umr_v1.engine import rebalance, backtest, metrics
from umr_v1.factors import eligible_universe
from umr_v1.pipeline import load_config, run

EXAMPLE, _ = example_paths()

class LedgerBoundaryTests(unittest.TestCase):
    def test_duplicate_ranked_symbols_are_rejected(self):
        with self.assertRaises(ValueError):
            rebalance({},100,{'A':10,'B':10},{'A':True,'B':True},['A','A','B'],2,0)

    def test_research_unit_scale_does_not_erase_holdings(self):
        for scale in [1.,1e14]:
            with self.subTest(scale=scale):
                units,cash,_,_=rebalance({},100,{'A':10*scale},{'A':True},['A'],1,0)
                held,cash,_,_=rebalance(units,cash,{'A':10*scale},{'A':True},['A'],1,0)
                self.assertAlmostEqual(cash+held['A']*10*scale,100)

    def test_small_unit_trade_still_has_a_ledger_entry(self):
        units,cash,cost,trades=rebalance({},100,{'A':1e14},{'A':True},['A'],1,.001)
        self.assertEqual(len(trades),1)
        self.assertAlmostEqual(sum(t['linear_cost'] for t in trades),cost)

    def test_invalid_portfolio_state_is_rejected(self):
        states=[({'A':-1},100),({'A':float('nan')},100),({},float('nan')),({'A':10},-1)]
        for units,cash in states:
            with self.subTest(units=units,cash=cash):
                with self.assertRaises(ValueError):
                    rebalance(units,cash,{'A':10},{'A':True},['A'],1,.001)

    def test_boolean_slot_count_is_rejected(self):
        with self.assertRaises(ValueError):
            rebalance({},100,{'A':10},{'A':True},['A'],True,0)

    def test_metrics_require_a_one_dimensional_path(self):
        with self.assertRaises(ValueError):
            metrics([[1.,1.1],[1.2,1.3]])

    def test_two_hundred_random_portfolios_conserve_wealth(self):
        rng=np.random.default_rng(184)
        names=['A','B','C','D']
        for _ in range(200):
            prices=dict(zip(names,np.exp(rng.uniform(-5,15,4))))
            values=dict(zip(names,rng.uniform(0,100,4)))
            units={s:values[s]/prices[s] for s in names}
            cash=float(rng.uniform(0,100));allowed=dict(zip(names,rng.random(4)>.3))
            ranked=list(rng.permutation(names));rate=float(rng.uniform(0,.01))
            before=cash+sum(units[s]*prices[s] for s in names)
            new,remaining,cost,trades=rebalance(units,cash,prices,allowed,ranked,4,rate)
            after=remaining+sum(q*prices[s] for s,q in new.items())
            self.assertAlmostEqual(before,after+cost,places=8)
            self.assertAlmostEqual(cost,sum(t['linear_cost'] for t in trades),places=8)
            self.assertGreaterEqual(remaining,0)
            self.assertTrue(all(q>=0 and np.isfinite(q) for q in new.values()))
            for symbol in units:
                if not allowed[symbol]:self.assertEqual(new[symbol],units[symbol])

class InputBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        for file in EXAMPLE.iterdir():shutil.copyfile(file,self.root/file.name)

    def tearDown(self):self.tmp.cleanup()

    def _config(self,values):
        path=self.root/'config.json';path.write_text(json.dumps(values),encoding='utf-8')
        return path

    def test_boolean_fee_is_not_a_numeric_cost(self):
        with self.assertRaises(ValueError):load_config(self._config({'commission_bps':True}))

    def test_invalid_coverage_has_a_clear_validation_error(self):
        with self.assertRaises(ValueError):load_config(self._config({'min_coverage':'many'}))

    def test_non_object_json_configuration_is_rejected(self):
        with self.assertRaises(ValueError):load_config(self._config(['top_n']))

    def test_numeric_evaluation_date_is_not_a_timestamp(self):
        with self.assertRaises(ValueError):load_config(self._config({'evaluation_start':20200102}))

    def test_zero_capital_rejected_before_running(self):
        with self.assertRaises(ValueError):load_config(self._config({'initial_cash':0}))

    def test_blank_exposure_group_is_rejected(self):
        frame=pd.read_csv(self.root/'instruments.csv',keep_default_na=False)
        frame.loc[0,'group']='   ';frame.to_csv(self.root/'instruments.csv',index=False)
        with self.assertRaises(ValueError):load_data(self.root)

    def test_prices_before_listing_are_rejected(self):
        frame=pd.read_csv(self.root/'instruments.csv',keep_default_na=False)
        frame.loc[0,'list_date']='2022-01-01';frame.to_csv(self.root/'instruments.csv',index=False)
        with self.assertRaises(ValueError):load_data(self.root)

    def test_adjusted_price_overflow_is_rejected(self):
        frame=pd.read_csv(self.root/'prices.csv')
        frame['adj_factor']=frame.adj_factor.astype(float)
        frame.loc[0,['open','high','low','close','pre_close']]=1e200
        frame.loc[0,'adj_factor']=1e200;frame.to_csv(self.root/'prices.csv',index=False)
        with self.assertRaises(ValueError):load_data(self.root)

    def test_short_calendar_is_not_one_year_of_coverage(self):
        calendar,bars,meta,_=load_data(self.root)
        short=calendar[:150]
        selected=eligible_universe(short[-1],bars[bars.date.isin(short)],meta,short)
        self.assertEqual(selected,[])

    def test_delisting_day_is_not_an_eligible_price_row(self):
        frame=pd.read_csv(self.root/'instruments.csv',keep_default_na=False)
        frame.loc[0,'delist_date']='2022-01-01';frame.to_csv(self.root/'instruments.csv',index=False)
        with self.assertRaises(ValueError):load_data(self.root)

    def test_manifest_hashes_bytes_used_not_later_disk_contents(self):
        expected=hashlib.sha256((self.root/'prices.csv').read_bytes()).hexdigest()
        def change_source(*args):
            (self.root/'prices.csv').write_text('changed during run',encoding='utf-8')
        out=self.root/'run'
        with patch('umr_v1.pipeline._chart',side_effect=change_source):
            run(self.root,out)
        manifest=json.loads((out/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['input_sha256']['prices.csv'],expected)
        self.assertNotEqual(expected,hashlib.sha256((self.root/'prices.csv').read_bytes()).hexdigest())

    def test_string_synthetic_marker_is_rejected_before_output(self):
        (self.root/'dataset.json').write_text('{"synthetic":"false"}',encoding='utf-8')
        out=self.root/'run'
        with self.assertRaises(ValueError):run(self.root,out)
        self.assertFalse(out.exists())

if __name__=='__main__':unittest.main()
