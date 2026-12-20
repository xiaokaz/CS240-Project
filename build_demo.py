"""Run with the Python installation containing both NumPy and PyInstaller."""
import os
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
build = Path("build").resolve()
build.mkdir(exist_ok=True)
subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                '-F', '-w', '--log-level', 'WARN', '--distpath', str(base),
                '--specpath', str(build), '--workpath', str(build/'work'),
                '-n', 'RaBitQ-Demo', '--add-data', str(base/'data')+os.pathsep+'data',
                str(base/'demo.py')], check=True)
