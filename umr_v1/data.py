"""Provider-neutral CSV inputs; no downloads and no implicit data filling."""
from pathlib import Path
from io import BytesIO
import numpy as np
import pandas as pd

PRICE_COLUMNS = ['date', 'symbol', 'open', 'high', 'low', 'close', 'pre_close',
                 'adj_factor', 'amount', 'tradable']

def _dates(frame, name, nullable=False):
    values = frame[name].replace('', pd.NA)
    parsed = pd.to_datetime(values, format='%Y-%m-%d', errors='coerce')
    if (parsed.isna() & (values.notna() if nullable else True)).any():
        raise ValueError(f'{name}: expected YYYY-MM-DD')
    frame[name] = parsed

def load_data(folder, snapshot=None):
    """Load and validate calendar, ETF bars, instrument metadata and benchmark."""
    folder = Path(folder)
    def source(name):
        return BytesIO(snapshot[name]) if snapshot is not None else folder/name
    cal = pd.read_csv(source('calendar.csv'), dtype={'date': str})
    if list(cal.columns) != ['date']:
        raise ValueError('calendar.csv must contain only date')
    _dates(cal, 'date')
    if cal.date.duplicated().any() or not cal.date.is_monotonic_increasing:
        raise ValueError('calendar dates must be unique and ascending')
    calendar = pd.DatetimeIndex(cal.date)
    if len(calendar) < 150:
        raise ValueError('at least 150 sessions including warmup are required')
    bars = pd.read_csv(source('prices.csv'), dtype={'symbol': str})
    if not set(PRICE_COLUMNS) <= set(bars):
        raise ValueError(f'prices.csv requires {PRICE_COLUMNS}')
    _dates(bars, 'date')
    if bars[['date', 'symbol']].isna().any().any() or bars.duplicated(['date','symbol']).any():
        raise ValueError('prices have null or duplicate keys')
    if not bars.date.isin(calendar).all():
        raise ValueError('price dates must belong to calendar')
    for col in PRICE_COLUMNS[2:]:
        bars[col] = pd.to_numeric(bars[col], errors='raise')
    if not np.isfinite(bars[PRICE_COLUMNS[2:]].to_numpy(float)).all():
        raise ValueError('provided bars must be finite; omit missing rows, never fill them')
    if not bars[['open','high','low','close','pre_close','adj_factor']].gt(0).all().all():
        raise ValueError('prices and adjustment factors must be positive')
    with np.errstate(over='ignore',under='ignore'):
        adjusted = bars[['open','high','low','close','pre_close']].mul(bars.adj_factor,axis=0).to_numpy(float)
    if not np.isfinite(adjusted).all() or (adjusted <= 0).any():
        raise ValueError('adjusted prices must remain finite and positive')
    if not (bars.high >= bars[['open','close','low']].max(axis=1)).all() or not (bars.low <= bars[['open','close','high']].min(axis=1)).all():
        raise ValueError('invalid OHLC envelope')
    if not bars.tradable.isin([0,1]).all() or bars.amount.lt(0).any():
        raise ValueError('tradable must be 0/1 and amount non-negative')
    meta = pd.read_csv(source('instruments.csv'), dtype=str, keep_default_na=False)
    required = ['symbol','group','list_date','delist_date']
    if not set(required) <= set(meta) or meta.symbol.str.strip().eq('').any() or meta.symbol.duplicated().any() or meta['group'].str.strip().eq('').any():
        raise ValueError(f'instruments.csv requires unique symbols and {required}')
    _dates(meta,'list_date');_dates(meta,'delist_date',nullable=True)
    if ((meta.delist_date.notna()) & (meta.delist_date <= meta.list_date)).any():
        raise ValueError('delist_date must be after list_date')
    if not set(bars.symbol) <= set(meta.symbol):
        raise ValueError('price symbol not found in instruments')
    lifecycle = bars[['symbol','date']].merge(meta[required],on='symbol',validate='many_to_one')
    if (lifecycle.date < lifecycle.list_date).any() or ((lifecycle.delist_date.notna()) & (lifecycle.date >= lifecycle.delist_date)).any():
        raise ValueError('price rows must be within [list_date, delist_date)')
    benchmark = pd.read_csv(source('benchmark.csv'))
    if not {'date','close'} <= set(benchmark):
        raise ValueError('benchmark.csv requires date and close')
    _dates(benchmark,'date')
    if benchmark.date.duplicated().any() or not benchmark.date.isin(calendar).all():
        raise ValueError('benchmark contains duplicate or off-calendar dates')
    benchmark['close'] = pd.to_numeric(benchmark.close,errors='raise')
    benchmark = benchmark.set_index('date').close.reindex(calendar)
    if benchmark.isna().any() or not np.isfinite(benchmark).all() or benchmark.le(0).any():
        raise ValueError('benchmark must cover the entire calendar with positive closes')
    # Corporate actions are represented by the supplied total-return adjustment factor.
    bars = bars.sort_values(['symbol','date']).reset_index(drop=True)
    return calendar, bars, meta.set_index('symbol'), benchmark
