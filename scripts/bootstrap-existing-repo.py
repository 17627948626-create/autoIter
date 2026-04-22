#!/usr/bin/env python3
from __future__ import annotations

import sys

from autoiter.cli import main


if __name__ == "__main__":
    raise SystemExit(main(["bootstrap-existing-repo", *sys.argv[1:]]))
