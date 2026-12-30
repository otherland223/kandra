#!/usr/bin/env python3
"""Turn the lab hooks off (removes only our entries; the scientist's own settings stay). Turn on again: hooks_off.py --on

@relation(R-SET-4, scope=file)
"""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, os.path.join(here, "settings_merge.py"),
                          "add" if "--on" in sys.argv else "remove"]))
