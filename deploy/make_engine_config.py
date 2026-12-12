"""Write an engine config that points MATIVEO at the downloaded MACE-MP small checkpoint.

Run after:  python -c "from mace.calculators import mace_mp; mace_mp(model='small', device='cpu')"
"""
import argparse, glob, json, os
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--out', default=str(Path(__file__).resolve().parents[1] / 'engine-config.local.json'))
a = p.parse_args()
found = [x for x in glob.glob(os.path.expanduser('~/.cache/mace/*')) if os.path.isfile(x)]
found.sort(key=lambda x: 'mace128L0' not in x)  # prefer MACE-MP small
if not found:
    raise SystemExit("No MACE checkpoint in ~/.cache/mace. Run: python -c \"from mace.calculators import mace_mp; mace_mp(model='small', device='cpu')\"")
Path(a.out).write_text(json.dumps({'mace_model': found[0]}, indent=2) + '\n')
print('MACE checkpoint:', found[0])
print('Engine config written:', a.out)
