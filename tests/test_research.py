from pathlib import Path
import shutil,tempfile,unittest
import numpy as np
import pandas as pd
from umr_v1.data import load_data
from umr_v1.factors import calculate_factors,eligible_universe
from umr_v1.engine import rebalance,backtest,metrics
from umr_v1.bundled import example_paths

ROOT=Path(__file__).resolve().parents[1]
EXAMPLE,CONFIG=example_paths()

class FactorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.calendar,cls.bars,cls.meta,cls.benchmark=load_data(EXAMPLE)

    def test_bundled_example_and_config_exist(self):
        self.assertTrue(CONFIG.is_file())
        self.assertEqual(len(list(EXAMPLE.glob('*.csv'))),4)
        self.assertTrue((EXAMPLE/'dataset.json').is_file())

    def test_future_prices_do_not_change_past_factors(self):
        symbol=self.bars.symbol.iloc[0]
        bars=self.bars[self.bars.symbol.eq(symbol)].copy()
        cutoff=self.calendar[210]
        expected=calculate_factors(bars,self.benchmark,self.calendar)[symbol].loc[:cutoff]
        future=bars.date>cutoff
        bars.loc[future,['open','high','low','close','pre_close']]*=3
        actual=calculate_factors(bars,self.benchmark,self.calendar)[symbol].loc[:cutoff]
        pd.testing.assert_frame_equal(expected,actual)

    def test_formula_matches_manual_weighted_sum(self):
        symbol=self.bars.symbol.iloc[0]
        b=self.bars[self.bars.symbol.eq(symbol)].set_index('date').reindex(self.calendar)
        result=calculate_factors(self.bars[self.bars.symbol.eq(symbol)],self.benchmark,self.calendar)[symbol]
        tr=pd.concat([b.high-b.low,(b.high-b.pre_close).abs(),(b.low-b.pre_close).abs()],axis=1).max(axis=1)/b.pre_close
        contribution=(tr.rolling(10).mean()-tr)*((b.close*b.adj_factor).pct_change(fill_method=None)-self.benchmark.pct_change(fill_method=None))
        weights=2.**(-np.arange(19,-1,-1)/10);weights/=weights.sum()
        self.assertAlmostEqual(result.TR_UMR20.iloc[80],float(contribution.iloc[61:81].to_numpy()@weights),14)

    def test_missing_day_invalidates_full_window(self):
        symbol=self.bars.symbol.iloc[0]
        b=self.bars[self.bars.symbol.eq(symbol)]
        b=b[b.date.ne(self.calendar[190])]
        result=calculate_factors(b,self.benchmark,self.calendar)[symbol]
        self.assertTrue(pd.isna(result.loc[self.calendar[200],'MOM20']))
        self.assertTrue(pd.isna(result.loc[self.calendar[200],'TR_UMR120']))

    def test_universe_does_not_admit_future_listing(self):
        day=pd.Timestamp('2020-12-31')
        actual=eligible_universe(day,self.bars,self.meta,self.calendar)
        self.assertNotIn('ETF16',actual)
        groups=self.meta.loc[actual,'group']
        self.assertEqual(groups.nunique(),len(actual))

    def test_duplicate_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)
            for name in ['calendar.csv','prices.csv','instruments.csv','benchmark.csv']:
                shutil.copyfile(EXAMPLE/name,target/name)
            b=pd.read_csv(target/'prices.csv')
            pd.concat([b,b.iloc[:1]]).to_csv(target/'prices.csv',index=False)
            with self.assertRaisesRegex(ValueError,'duplicate'):
                load_data(target)

class ExecutionTests(unittest.TestCase):
    def test_first_trade_is_next_session(self):
        days=pd.bdate_range('2020-01-01',periods=3)
        bars=pd.DataFrame({'date':days,'symbol':'A','open':[10,20,20],
                           'close':[10,20,20],'adj_factor':1.,'tradable':1})
        eq,trades,_=backtest(days,bars,{days[0]:['A']},top_n=1,commission_bps=0,slippage_bps=0,initial_cash=100)
        self.assertEqual(eq.holding_count.iloc[0],0)
        self.assertEqual(trades.execution_date.iloc[0],days[1])
        self.assertAlmostEqual(trades.units_delta.iloc[0],5.)
        self.assertAlmostEqual(eq.equity.iloc[-1],100.)

    def test_linear_cost_and_cash_conservation(self):
        units,cash,cost,trades=rebalance({},100.,{'A':10.},{'A':True},['A'],1,.01)
        self.assertAlmostEqual(units['A']*10,100/1.01,10)
        self.assertAlmostEqual(cost,100-100/1.01,10)
        self.assertAlmostEqual(cash+units['A']*10+cost,100.,10)
        self.assertGreaterEqual(cash,0)

    def test_untradable_holdings_freeze(self):
        units,cash,cost,_=rebalance({'A':5.},50.,{'A':10.,'B':10.},{'A':False,'B':True},['B'],2,.001)
        self.assertEqual(units['A'],5.)
        self.assertGreater(units['B'],0)
        self.assertAlmostEqual(cash+sum(q*10 for q in units.values())+cost,100.)

    def test_empty_ranking_sells_to_cash(self):
        units,cash,cost,_=rebalance({'A':10.},0.,{'A':10.},{'A':True},[],10,.001)
        self.assertEqual(units,{})
        self.assertAlmostEqual(cash,99.9)
        self.assertAlmostEqual(cost,.1)

    def test_held_asset_missing_mark_fails(self):
        with self.assertRaisesRegex(ValueError,'opening mark'):
            rebalance({'A':1.},0.,{}, {},[],1,0)

    def test_no_leverage_and_insufficient_candidates_keep_cash(self):
        units,cash,cost,_=rebalance({},100.,{'A':10.},{'A':True},['A'],10,.001)
        self.assertGreater(cash,89.)
        self.assertLessEqual(units['A']*10+cash,100.)

    def test_metrics_known_drawdown(self):
        m=metrics([1.,1.2,.9,1.1])
        self.assertAlmostEqual(m['max_drawdown'],-.25)
        self.assertAlmostEqual(m['total_return'],.1)
        self.assertIsNone(metrics([1.,1.,1.])['sharpe_rf0'])

if __name__=='__main__':unittest.main()
