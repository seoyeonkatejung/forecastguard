"""Public hosting entry point; local persistent use remains app.py."""
import os
import runpy
from pathlib import Path
os.environ['FORECASTGUARD_HOSTED']='1'
runpy.run_path(str(Path(__file__).with_name('app.py')),run_name='__main__')
