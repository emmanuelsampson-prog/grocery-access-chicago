"""Build the Chicago research website with Quarto.

The publishing workflow calls this script. It installs Quarto when it is not
already available, writes index.qmd from the shared narrative and renders the
page to the repository root (see scripts/publish_site.py).
"""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[1]


def ensure_quarto():
    candidates = [shutil.which('quarto'), Path(sysconfig.get_path('scripts')) / 'quarto',
                  Path(sysconfig.get_path('scripts', f'{os.name}_user')) / 'quarto']
    found = next((str(c) for c in candidates if c and Path(c).exists()), None)
    if found:
        return found
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet', 'quarto-cli'], check=True)
    for c in candidates[1:]:
        if c.exists():
            return str(c)
    return shutil.which('quarto') or 'quarto'


if __name__ == '__main__':
    quarto = ensure_quarto()
    subprocess.run([sys.executable, str(ROOT / 'scripts/publish_site.py'), '--quarto', quarto], check=True, cwd=ROOT)
