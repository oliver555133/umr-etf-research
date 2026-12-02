"""Multi-asset adjusted-total-return research ledger, not a brokerage simulator."""
import numpy as np
import pandas as pd

def rebalance(units,cash,open_prices,tradable,ranked,top_n,cost_rate):
    """Freeze blocked holdings; select executable candidates at the next open.

    The target keeps 1/top_n of the available post-cost wealth per selected slot.
    Empty slots stay in zero-interest cash. Fees/slippage are a linear one-side
    notional deduction; bisection prevents cost-induced cash borrowing.
    """
    if type(top_n) is not int or top_n <= 0 or isinstance(cost_rate,bool) or not 0 <= cost_rate < .1:
        raise ValueError('invalid top_n or cost rate')
    if not np.isfinite(cash) or cash < 0 or any(not np.isfinite(q) or q < 0 for q in units.values()):
        raise ValueError('long-only holdings and cash must be finite and nonnegative')
    if len(ranked) != len(set(ranked)):
        raise ValueError('ranked symbols must be unique')
    # Adjusted research units have no natural minimum size: even tiny units can
    # carry substantial value when the provider rescales its adjustment factor.
    held = {s:q for s,q in units.items() if q > 0}
    if any(s not in open_prices or not np.isfinite(open_prices[s]) or open_prices[s] <= 0 for s in held):
        raise ValueError('missing opening mark for an existing holding; no implicit carry')
    frozen = {s:q for s,q in held.items() if not tradable.get(s,False)}
    candidates = [s for s in ranked if s not in frozen and tradable.get(s,False)
                  and np.isfinite(open_prices.get(s,np.nan)) and open_prices[s]>0]
    chosen = candidates[:max(0,top_n-len(frozen))]
    wealth = cash+sum(q*open_prices[s] for s,q in held.items())
    frozen_value = sum(q*open_prices[s] for s,q in frozen.items())
    if not np.isfinite(wealth) or wealth <= 0:
        raise ValueError('portfolio wealth must be positive')
    available = wealth-frozen_value
    names = sorted(set(held)|set(chosen))
    old = {s:held.get(s,0)*open_prices.get(s,0) for s in names if s not in frozen}
    # Freeze existing blocked positions, then use a fixed-slot allocation of free capital.
    free_slots = max(1,top_n-len(frozen))
    allocation = {s:1/free_slots for s in chosen}
    def turnover(budget):
        return sum(abs(budget*allocation.get(s,0)-old.get(s,0)) for s in names if s not in frozen)
    low,high=0.,max(0.,available)
    for _ in range(70):
        middle=(low+high)/2
        if middle+cost_rate*turnover(middle) > available:high=middle
        else:low=middle
    budget=(low+high)/2
    fee=cost_rate*turnover(budget)
    result=dict(frozen)
    result.update({s:budget*w/open_prices[s] for s,w in allocation.items()})
    cash_after=wealth-sum(q*open_prices[s] for s,q in result.items())-fee
    if cash_after < -1e-7*wealth:
        raise ArithmeticError('rebalance would borrow cash')
    trades=[]
    for symbol in names:
        delta=result.get(symbol,0)-held.get(symbol,0)
        if delta != 0:
            trades.append({'symbol':symbol,'units_delta':delta,'research_open':open_prices[symbol],
                           'notional':abs(delta)*open_prices[symbol],
                           'linear_cost':abs(delta)*open_prices[symbol]*cost_rate})
    return result,max(cash_after,0.),fee,trades

def backtest(calendar,bars,schedules,top_n=10,commission_bps=5,slippage_bps=5,initial_cash=1_000_000):
    """Schedules map signal dates to score-ranked symbols; execute only at T+1 open."""
    if not np.isfinite(initial_cash) or initial_cash<=0:
        raise ValueError('initial_cash must be positive')
    costs=np.asarray([commission_bps,slippage_bps],dtype=float)
    if not np.isfinite(costs).all() or (costs<0).any():raise ValueError('costs must be nonnegative')
    cost_rate=float(costs.sum()/10_000)
    frames={day:frame.set_index('symbol') for day,frame in bars.groupby('date')}
    units={};cash=float(initial_cash);rows=[];trades=[];positions=[]
    for i,day in enumerate(calendar):
        frame=frames.get(day,pd.DataFrame())
        opens=(frame.open*frame.adj_factor).to_dict() if not frame.empty else {}
        closes=(frame.close*frame.adj_factor).to_dict() if not frame.empty else {}
        tradable=frame.tradable.astype(bool).to_dict() if not frame.empty else {}
        fee=0.
        if i>0 and calendar[i-1] in schedules:
            units,cash,fee,new_trades=rebalance(units,cash,opens,tradable,schedules[calendar[i-1]],top_n,cost_rate)
            for trade in new_trades:
                trades.append({'signal_date':calendar[i-1],'execution_date':day,**trade})
        if any(s not in closes or not np.isfinite(closes[s]) for s in units):
            raise ValueError('missing closing mark for a holding; provide valid valuation data')
        market_value=sum(q*closes[s] for s,q in units.items())
        equity=cash+market_value
        rows.append({'date':day,'equity':equity,'cash':cash,'market_value':market_value,'cost':fee,'holding_count':len(units)})
        positions.extend({'date':day,'symbol':s,'research_units':q,'weight':q*closes[s]/equity} for s,q in units.items())
    equity=pd.DataFrame(rows)
    equity['nav']=equity.equity/initial_cash
    equity['daily_return']=equity.nav.pct_change(fill_method=None).fillna(0)
    return equity,pd.DataFrame(trades,columns=['signal_date','execution_date','symbol','units_delta','research_open','notional','linear_cost']),pd.DataFrame(positions,columns=['date','symbol','research_units','weight'])

def metrics(nav):
    values=np.asarray(nav,dtype=float)
    if values.ndim != 1 or values.size<2 or not np.isfinite(values).all() or (values<=0).any():
        raise ValueError('metrics require at least two finite positive NAVs')
    r=values[1:]/values[:-1]-1
    vol=float(r.std(ddof=1)) if len(r)>1 else 0.
    return {'total_return':float(values[-1]/values[0]-1),
            'annual_return':float((values[-1]/values[0])**(252/(len(values)-1))-1),
            'annual_volatility':vol*np.sqrt(252),
            'sharpe_rf0':float(r.mean()/vol*np.sqrt(252)) if vol>1e-14 else None,
            'max_drawdown':float((values/np.maximum.accumulate(values)-1).min())}
