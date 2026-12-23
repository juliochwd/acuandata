"""Access to the BPS (Statistics Indonesia) WebAPI, using only the Python standard library.

This package is the single place that talks to BPS. The `bps.py` command line and the MCP server
both call it, so a fix here reaches every harness. It runs on Python 3.9 or later.
"""

__version__ = "0.1.0"

ATTRIBUTION = "Layanan ini menggunakan API Badan Pusat Statistik (BPS)."
