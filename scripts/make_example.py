"""Generate an artificial dataset without market-data APIs or original research files."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd

def generate(folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(2026)
    dates=pd.bdate_range('2019-01-01','2023-12-29')
    n=len(dates);market=rng.normal(.00012,.010,n)
    market += .0004*np.sin(np.arange(n)/130)
    benchmark=1000*np.exp(np.cumsum(market))
    pd.DataFrame({'date':dates}).to_csv(folder/'calendar.csv',index=False,date_format='%Y-%m-%d')
    pd.DataFrame({'date':dates,'close':benchmark}).to_csv(folder/'benchmark.csv',index=False,date_format='%Y-%m-%d',float_format='%.10g')
    rows=[];meta=[]
    for i in range(16):
        symbol=f'ETF{i+1:02d}';listing=pd.Timestamp('2021-01-04') if i==15 else pd.Timestamp('2010-01-01')
        meta.append({'symbol':symbol,'group':f'EXPOSURE{i%12:02d}','list_date':listing.strftime('%Y-%m-%d'),'delist_date':''})
        ret=(.65+.04*i)*market+rng.normal(.00004,.006+.0002*i,n)
        close=(2+i/10)*np.exp(np.cumsum(ret));previous=np.r_[close[0]/np.exp(ret[0]),close[:-1]]
        opening=previous*np.exp(ret*.35+rng.normal(0,.001,n))
        amplitude=np.abs(rng.normal(.007,.003,n))
        high=np.maximum(opening,close)*(1+amplitude);low=np.minimum(opening,close)/(1+amplitude)
        for j,day in enumerate(dates):
            if day<listing:continue
            rows.append({'date':day,'symbol':symbol,'open':opening[j],'high':high[j],'low':low[j],
                         'close':close[j],'pre_close':previous[j],'adj_factor':1.,
                         'amount':float((i+1)*1_000_000*np.exp(rng.normal(0,.1))),'tradable':1})
    pd.DataFrame(rows).to_csv(folder/'prices.csv',index=False,date_format='%Y-%m-%d',float_format='%.10g')
    pd.DataFrame(meta).to_csv(folder/'instruments.csv',index=False)
    (folder/'dataset.json').write_text(json.dumps({'synthetic':True,'seed':2026,'description':'Artificial correlated OHLC paths; business-day calendar, not an exchange calendar; not fitted to historical performance.'},indent=2),encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    generate(parser.parse_args().out)
