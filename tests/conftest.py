"""Settings for every test run."""
import os

# The matrix library starts a thread for every processor, and with several test files at once these get in each
# other's way: test_soft_loops.py took over 190 seconds instead of 5.  It reads this when numpy is first imported.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
