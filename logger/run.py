"""Every Claude+ hook starts here: run.py hooks/goal_gate.py [args]. It does nothing when that part is switched off or missing,
and gives the hooks the short names of the notebook tools and the agents (inside a plugin Claude Code makes them longer)."""
import io, os, runpy, sys
from pathlib import Path

PLUS = Path(__file__).resolve().parent


def main():
    script, off = PLUS / sys.argv[1], PLUS / "off.txt"
    if not script.is_file() or (off.is_file() and script.stem in off.read_text(encoding="utf-8").split()): return
    said = sys.stdin.buffer.read().decode("utf-8", "replace").replace('"mcp__plugin_claude-plus_logger__', '"mcp__logger__').replace('"claude-plus:', '"')
    sys.stdin = io.TextIOWrapper(io.BytesIO(said.encode()), encoding="utf-8")
    sys.argv = [str(script), *sys.argv[2:]]; sys.path.insert(0, str(script.parent))
    runpy.run_path(str(script), run_name="__main__")


main()
