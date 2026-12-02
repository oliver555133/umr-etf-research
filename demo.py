"""Run from any working directory: python /path/to/repository/demo.py --out /path/to/run."""
import argparse
from pathlib import Path
from umr_v1.pipeline import run
from umr_v1.bundled import example_paths

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Run the bundled synthetic ETF example')
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'runs/demo')
    args=parser.parse_args()
    data,config=example_paths()
    print(run(data,args.out,config).to_string(index=False))
