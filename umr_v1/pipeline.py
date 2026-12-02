"""End-to-end research runner with explicit data/config paths."""
from pathlib import Path
import hashlib
import json
import platform
from datetime import date
import numpy as np
import pandas as pd
from . import __version__
from .data import load_data
from .factors import FACTORS,calculate_factors,eligible_universe,month_end_sessions
from .engine import backtest,metrics

DEFAULTS={'top_n':10,'listing_years':1,'min_coverage':.98,'commission_bps':5.,
          'slippage_bps':5.,'initial_cash':1_000_000.,'evaluation_start':None}

def load_config(path=None):
    config=DEFAULTS.copy()
    if path:
        supplied=json.loads(Path(path).read_text(encoding='utf-8'))
        if not isinstance(supplied,dict):raise ValueError('configuration must be a JSON object')
        unknown=set(supplied)-set(config)
        if unknown:raise ValueError(f'unknown config options: {sorted(unknown)}')
        config.update(supplied)
    if type(config['top_n']) is not int or config['top_n']<1:raise ValueError('top_n must be a positive integer')
    if type(config['listing_years']) is not int or config['listing_years']<1:raise ValueError('listing_years must be a positive integer')
    for key in ['commission_bps','slippage_bps','initial_cash','min_coverage']:
        if type(config[key]) not in (int,float) or not np.isfinite(config[key]) or config[key]<0:
            raise ValueError(f'{key} must be finite and nonnegative')
    if not 0<config['min_coverage']<=1:raise ValueError('min_coverage must be in (0,1]')
    if config['initial_cash']<=0:raise ValueError('initial_cash must be positive')
    start=config['evaluation_start']
    if start is not None:
        if not isinstance(start,str):raise ValueError('evaluation_start must be YYYY-MM-DD or null')
        try:
            if date.fromisoformat(start).isoformat()!=start:raise ValueError()
            pd.Timestamp(start).as_unit('ns')
        except (ValueError,OverflowError) as error:
            raise ValueError('evaluation_start must be YYYY-MM-DD or null') from error
    if config['commission_bps']+config['slippage_bps']>=1000:raise ValueError('combined one-side cost must be below 1000 bps')
    return config

def run(data_dir,out_dir,config_path=None):
    data_dir=Path(data_dir);out_dir=Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):raise ValueError('output directory must be new or empty')
    config=load_config(config_path)
    # Parse and fingerprint the same captured bytes, even if the source is
    # modified later during a long run. This is not a multi-file atomic snapshot.
    snapshot={name:(data_dir/name).read_bytes() for name in ['calendar.csv','prices.csv','instruments.csv','benchmark.csv']}
    if (data_dir/'dataset.json').exists():snapshot['dataset.json']=(data_dir/'dataset.json').read_bytes()
    synthetic=_is_synthetic(snapshot)
    calendar,bars,meta,benchmark=load_data(data_dir,snapshot)
    factors=calculate_factors(bars,benchmark,calendar)
    start=pd.Timestamp(config['evaluation_start']) if config['evaluation_start'] else calendar[0]+pd.DateOffset(years=1)
    evaluation=calendar[calendar>=start]
    if len(evaluation)<40:raise ValueError('evaluation requires at least 40 sessions after warmup')
    schedule_dates=month_end_sessions(calendar)
    schedule_dates=schedule_dates[(schedule_dates>=evaluation[0]) & (schedule_dates<evaluation[-1])]
    schedules={factor:{} for factor in FACTORS};score_rows=[];ic_rows=[]
    for day in schedule_dates:
        universe=eligible_universe(day,bars,meta,calendar,config['listing_years'],config['min_coverage'])
        # Use the same complete-factor candidate universe for all five public comparisons.
        universe=[s for s in universe if np.isfinite(factors[s].loc[day,list(FACTORS)].to_numpy(float)).all()]
        for factor in FACTORS:
            ordered=sorted(universe,key=lambda s:(-float(factors[s].loc[day,factor]),s))
            schedules[factor][day]=ordered
            for rank,symbol in enumerate(ordered,1):
                score_rows.append({'signal_date':day,'symbol':symbol,'factor':factor,
                                   'score':float(factors[symbol].loc[day,factor]),'rank':rank})
            location=calendar.get_loc(day)
            if location+20<len(calendar) and len(ordered)>=3:
                forward=[];scores=[]
                for symbol in ordered:
                    data=bars[bars.symbol.eq(symbol)].set_index('date').reindex(calendar[location:location+21])
                    price=data.close*data.adj_factor
                    if price.notna().all():
                        forward.append(float(price.iloc[-1]/price.iloc[0]-1));scores.append(float(factors[symbol].loc[day,factor]))
                if len(forward)>=3 and np.std(forward)>0 and np.std(scores)>0:
                    ic=float(pd.Series(scores).rank().corr(pd.Series(forward).rank()))
                    ic_rows.append({'signal_date':day,'factor':factor,'horizon_sessions':20,'count':len(forward),'rank_ic':ic})
    if not score_rows:raise ValueError('no eligible signals; check warmup, listing dates and coverage')
    out_dir.mkdir(parents=True,exist_ok=True)
    comparison=[];curves={}
    for factor in FACTORS:
        eq,trades,positions=backtest(evaluation,bars,schedules[factor],config['top_n'],
                                    config['commission_bps'],config['slippage_bps'],config['initial_cash'])
        trial=out_dir/factor;trial.mkdir()
        for name,frame in [('equity',eq),('trades',trades),('positions',positions)]:
            frame.to_csv(trial/f'{name}.csv',index=False,date_format='%Y-%m-%d')
        row={'factor':factor,**metrics(eq.nav),'trades':len(trades),'cost':float(eq.cost.sum())}
        comparison.append(row);curves[factor]=eq.nav.to_numpy()
    summary=pd.DataFrame(comparison);summary.to_csv(out_dir/'metrics.csv',index=False)
    pd.DataFrame(score_rows).to_csv(out_dir/'signals.csv',index=False,date_format='%Y-%m-%d')
    pd.DataFrame(ic_rows,columns=['signal_date','factor','horizon_sessions','count','rank_ic']).to_csv(out_dir/'rank_ic.csv',index=False,date_format='%Y-%m-%d')
    bench=benchmark.reindex(evaluation);curves['Benchmark (price)']=(bench/bench.iloc[0]).to_numpy()
    _chart(evaluation,curves,out_dir/'comparison.png')
    inputs={name:hashlib.sha256(content).hexdigest() for name,content in snapshot.items()}
    manifest={'implementation':'public V1 independent research ledger','version':__version__,'python':platform.python_version(),
              'packages':{'numpy':np.__version__,'pandas':pd.__version__},'config':config,'input_sha256':inputs,
              'evaluation_start':evaluation[0].strftime('%Y-%m-%d'),'evaluation_end':evaluation[-1].strftime('%Y-%m-%d'),
              'synthetic_data':synthetic,'accounting':'ADJUSTED_TOTAL_RETURN_FRACTIONAL_RESEARCH',
              'execution':'next calendar session open; contemporaneous tradability mask',
              'status':'SUCCESS'}
    (out_dir/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    (out_dir/'report.md').write_text(_report(summary,manifest),encoding='utf-8')
    return summary

def _is_synthetic(snapshot):
    if 'dataset.json' not in snapshot:return False
    marker=json.loads(snapshot['dataset.json'])
    if not isinstance(marker,dict) or type(marker.get('synthetic',False)) is not bool:
        raise ValueError('dataset.json synthetic must be a boolean')
    return marker.get('synthetic',False)

def _report(summary,manifest):
    lines=['# Public V1 run', '', 'Dataset: '+('SYNTHETIC demonstration, not investment performance.' if manifest['synthetic_data'] else 'User-supplied data.'),
           '',f"Period: {manifest['evaluation_start']} to {manifest['evaluation_end']}",
           '', '| Factor | CAGR | Sharpe RF=0 | Max drawdown |', '|---|---:|---:|---:|']
    for row in summary.itertuples():
        sharpe=f'{row.sharpe_rf0:.3f}' if pd.notna(row.sharpe_rf0) else 'n/a'
        lines.append(f'| {row.factor} | {row.annual_return:.2%} | {sharpe} | {row.max_drawdown:.2%} |')
    lines += ['', 'Benchmark is a price series. Signals are known at close and executed at the next session open.',
              'This public ledger uses fractional adjusted-total-return units and linear costs. It does not implement lots, minimum commissions, cash dividend receivables or market impact.',
              '20-session RankIC labels overlap. IC is descriptive; no statistical significance claim is made.']
    return '\n'.join(lines)+'\n'

def _chart(dates,curves,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(10,5.6),sharex=True,height_ratios=[2,1],layout='constrained')
    colors={'TR_UMR120':'#007e87','MOM20':'#c2794b','REV20':'#a1a8ae','TR_UMR20':'#9abcc3','TR_UMR60':'#6585aa','Benchmark (price)':'#535b68'}
    for name,nav in curves.items():
        axes[0].plot(dates,nav,label=name,color=colors[name],lw=1.6 if name in ('TR_UMR120','MOM20') else .8)
        axes[1].plot(dates,(nav/np.maximum.accumulate(nav)-1)*100,color=colors[name],lw=.8)
    axes[0].set_title('Public V1 demonstration | supplied dataset',loc='left',weight='bold')
    axes[0].set_ylabel('Normalized NAV');axes[1].set_ylabel('Drawdown %')
    axes[0].legend(ncol=3,frameon=False,fontsize=8)
    for ax in axes:
        ax.grid(alpha=.15);ax.spines[['top','right']].set_visible(False)
    fig.savefig(path,dpi=160);plt.close(fig)
