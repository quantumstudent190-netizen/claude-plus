"""python score.py SONG|none OUT.wav [DROP_SECONDS_IN_SONG]   every sound on its beat, counted from the start of its scene (timeline.json)"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); from sounds import *
AT, end = {}, 0
for name, n in json.loads((HERE / "timeline.json").read_text()).items(): AT[name] = end; end += n
C, HOME = [], ""
DROP = ("answer", 2)   # scene and beat where the song opens; change it with your scenes
def scene(name): global HOME; HOME = name
def at(b, s, g=.3, pan=0): C.append((AT[HOME] + b, s, g, pan))
scene("ask"); at(.1, boing(), .15, -.2); at(.15, bell(4, .5), .12, -.2)
scene("answer"); at(2, thud(60), .7); at(2.1, bell(7), .2); at(2.35, bell(12), .2)
scene("end"); at(0, whoosh(.5, 500), .25); at(1.2, thud(46, 1), .7)
mix(C, end, sys.argv[2], sys.argv[1], float(sys.argv[3]) if len(sys.argv) > 3 else 0, AT[DROP[0]] + DROP[1])
