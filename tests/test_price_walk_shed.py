"""`loop_wall.py shed` giving up loops, three minutes of solving.  Its twin that gains loops is in
test_price_walk_loops.py.  tools/run_tests.py runs this file only when what it checks has changed (WHEN_CHANGED)."""
from test_price_walk_loops import shed_walk


def test_shed_walk_gives_up_a_loop_a_step(tmp_path):
    shed_walk(tmp_path, False)
