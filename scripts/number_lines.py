#!/usr/bin/env python
import sys
from pathlib import Path
if len(sys.argv) < 2:
    print('Usage: python number_lines.py <file>')
    sys.exit(1)
path = Path(sys.argv[1])
for i, line in enumerate(path.read_text().splitlines(), 1):
    print(f"{i:3}: {line}")
