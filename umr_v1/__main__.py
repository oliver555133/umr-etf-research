import argparse
from pathlib import Path
from .pipeline import run
from .bundled import example_paths

def main():
    parser=argparse.ArgumentParser(description='Standalone ETF UMR V1 research')
    parser.add_argument('command',choices=['demo','run'])
    parser.add_argument('--data',type=Path,help='directory containing the four input CSV files')
    parser.add_argument('--config',type=Path)
    parser.add_argument('--out',type=Path,required=True,help='new or empty output directory')
    args=parser.parse_args()
    if args.command=='demo':
        default_data,default_config=example_paths()
        data=args.data or default_data
        config=args.config or default_config
    else:
        if args.data is None:parser.error('run requires --data')
        data=args.data;config=args.config
    try:
        summary=run(data,args.out,config)
    except (ValueError,FileNotFoundError) as exc:
        parser.exit(2,f'Input error: {exc}\n')
    print(summary[['factor','annual_return','sharpe_rf0','max_drawdown']].to_string(index=False))
    print(f'Report: {args.out.resolve()/"report.md"}')

if __name__=='__main__':main()
