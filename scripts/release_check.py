"""Audit an explicit release allowlist; optionally create a clean source ZIP."""
from pathlib import Path
import argparse,json,re,zipfile

ROOT=Path(__file__).resolve().parents[1]

def check():
    manifest=json.loads((ROOT/'release_manifest.json').read_text(encoding='utf-8'))
    names=manifest['files']
    if len(names)!=len(set(names)):raise ValueError('duplicate release entries')
    private=re.compile(r'(?i)(?:(?<![a-z])[A-Z]:[\\/]|/home/|/mnt/[a-z]/|gh[pousr]_[a-zA-Z0-9]{20,}|github_pat_[a-zA-Z0-9_]{20,}|-----BEGIN .*PRIVATE KEY-----)')
    errors=[]
    for file in ROOT.rglob('*'):
        if not file.is_file():continue
        relative=file.relative_to(ROOT)
        if set(relative.parts)&{'.git','.review','runs','__pycache__','.venv','venv','build','dist','.pytest_cache'}:continue
        if any(part.endswith('.egg-info') for part in relative.parts) or file.suffix in {'.pyc','.zip','.log'}:continue
        if relative.as_posix() not in names:
            errors.append(f'unreviewed file outside release allowlist: {relative.as_posix()}')
    for name in names:
        path=(ROOT/name).resolve()
        if not path.is_relative_to(ROOT.resolve()) or not path.is_file():
            errors.append(f'missing or unsafe file: {name}');continue
        if any(part in {'.git','.env','research_runs','.review','__pycache__'} for part in Path(name).parts):
            errors.append(f'private directory in release: {name}')
        if path.suffix.lower() in {'.py','.md','.json','.toml','.txt','.yml','.csv','.svg'}:
            # The scanner's patterns themselves intentionally describe forbidden tokens.
            if name != 'scripts/release_check.py' and private.search(path.read_text(encoding='utf-8')):
                errors.append(f'local path or credential-like string: {name}')
    code='\n'.join((ROOT/name).read_text(encoding='utf-8') for name in names if name.endswith('.py') and not name.startswith('scripts/'))
    for forbidden in ['etf_rotation','lianghua.','umr_etf','pipeline_v9','risk_optimizer','risk_model_v14']:
        if forbidden in code:errors.append(f'non-public dependency: {forbidden}')
    if errors:raise ValueError('\n'.join(errors))
    return names

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--archive',type=Path)
    args=parser.parse_args();names=check()
    print(f'PASS: {len(names)} allowlisted files; no original-project imports or machine paths detected')
    if args.archive:
        if args.archive.exists():raise FileExistsError(args.archive)
        with zipfile.ZipFile(args.archive,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for name in sorted(names):archive.write(ROOT/name,'umr-etf-research/'+name)
        print(f'Created clean release archive: {args.archive.resolve()}')
