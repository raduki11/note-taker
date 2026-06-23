"""Enable ``python -m notetaker`` as an alias for the console script."""

import sys

from notetaker.cli import main

if __name__ == "__main__":
    sys.exit(main())
