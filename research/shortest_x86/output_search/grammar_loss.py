"""Measure the selected grammar on the aligned object file."""
import json
from pathlib import Path
import sys
from grammar_search import definitions
from sequence_loss import measure

if __name__=='__main__':
    print(json.dumps(measure(Path(sys.argv[1]),definitions,'grammar.json'),indent=2))
