import sys
from pathlib import Path

if len(sys.argv) != 2:
    print('Usage: python print_with_numbers.py <file>')
    sys.exit(1)

p = Path(sys.argv[1])
for i,l in enumerate(p.read_text().splitlines(), start=1):
    print(f'{i:4}: {l}')
