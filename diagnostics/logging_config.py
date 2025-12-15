# MIT License © 2025 Motohiro Suzuki
import logging
import sys

def setup_logging() -> None:
    root = logging.getLogger()
    if root.handlers:
        return
    root.setLevel(logging.INFO)
    h = logging.StreamHandler(sys.stdout)
    fmt = logging.Formatter("%(message)s")
    h.setFormatter(fmt)
    root.addHandler(h)
