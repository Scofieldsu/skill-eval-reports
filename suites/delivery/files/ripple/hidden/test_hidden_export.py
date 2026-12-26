import subprocess
import sys


def test_export_unchanged():
    out = subprocess.run([sys.executable, "tools/export_prices.py"], capture_output=True, text=True, check=True).stdout
    assert out.split() == ["cup,19.90", "bowl,35.00", "spoon,6.50"]
