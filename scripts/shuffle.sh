#!/bin/bash
# Prints its arguments in a random order, one per line, so the night run never searches
# sites or keywords in the same order twice.   scripts/shuffle.sh Naukri Indeed foundit
python3 -c 'import random,sys; a=sys.argv[1:]; random.shuffle(a); print("\n".join(a))' "$@"
