"""Locate example resources shipped with both source checkouts and wheels."""
from pathlib import Path

def example_paths():
    root=Path(__file__).resolve().parent/'resources'
    data=root/'example'
    config=root/'v1.json'
    if not config.is_file() or not (data/'prices.csv').is_file():
        raise FileNotFoundError('Bundled example resources are missing; reinstall the package or pass --data and --config.')
    return data,config
