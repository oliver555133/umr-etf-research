"""Causal V1 factors. The trailing risk average includes the current observation."""
import numpy as np
import pandas as pd

FACTORS = ('MOM20','REV20','TR_UMR20','TR_UMR60','TR_UMR120')

def calculate_factors(bars, benchmark, calendar):
    results = {}
    market_return = benchmark.reindex(calendar).pct_change(fill_method=None)
    for symbol, group in bars.groupby('symbol',sort=True):
        frame = group.set_index('date').reindex(calendar)
        adjusted = frame.close * frame.adj_factor
        etf_return = adjusted.pct_change(fill_method=None)
        tr = pd.concat([frame.high-frame.low, (frame.high-frame.pre_close).abs(),
                        (frame.low-frame.pre_close).abs()],axis=1).max(axis=1)/frame.pre_close
        tr = tr.where(frame[['high','low','pre_close']].notna().all(axis=1))
        risk_coefficient = tr.rolling(10,min_periods=10).mean()-tr
        contribution = risk_coefficient * (etf_return-market_return)
        mom = adjusted/adjusted.shift(20)-1
        # A missing intervening observation invalidates MOM20 too.
        mom = mom.where(adjusted.rolling(21,min_periods=21).count().eq(21))
        result = pd.DataFrame({'MOM20':mom,'REV20':-mom},index=calendar)
        for window in (20,60,120):
            weight = 2.0**(-np.arange(window-1,-1,-1)/(window/2))
            weight /= weight.sum()
            result[f'TR_UMR{window}'] = contribution.rolling(window,min_periods=window).apply(
                lambda values: float(values@weight),raw=True)
        results[symbol] = result
    return results

def month_end_sessions(calendar):
    """Last observed session per month; caller excludes the terminal unexecutable signal."""
    dates = pd.Series(calendar,index=calendar)
    return pd.DatetimeIndex(dates.groupby(calendar.to_period('M')).last())

def eligible_universe(day,bars,meta,calendar,listing_years=1,min_coverage=.98):
    """Dynamic lifecycle and coverage; one liquidity representative per supplied group."""
    cutoff = day-pd.DateOffset(years=listing_years)
    if len(calendar) == 0 or day not in calendar or calendar[0] > day-pd.DateOffset(years=1):
        return []
    expected = calendar[(calendar > day-pd.DateOffset(years=1)) & (calendar <= day)]
    today = bars[bars.date.eq(day)].set_index('symbol')
    candidates = []
    for symbol,row in meta.iterrows():
        if row.list_date > cutoff or (pd.notna(row.delist_date) and day >= row.delist_date):
            continue
        if symbol not in today.index or not bool(today.loc[symbol,'tradable']):
            continue
        history = bars[(bars.symbol.eq(symbol)) & bars.date.isin(expected)]
        if len(history)/len(expected) < min_coverage:
            continue
        liquidity = float(history.sort_values('date').tail(20).amount.median())
        candidates.append({'symbol':symbol,'group':row['group'],'liquidity':liquidity})
    if not candidates:
        return []
    table = pd.DataFrame(candidates).sort_values(['group','liquidity','symbol'],ascending=[True,False,True])
    return table.drop_duplicates('group').symbol.tolist()
