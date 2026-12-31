"""every text a person sees has its words in every language, and none goes past the door"""
import subprocess, sys
from pathlib import Path
sys.exit(subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).with_name("words.py")), "check"]).returncode)
