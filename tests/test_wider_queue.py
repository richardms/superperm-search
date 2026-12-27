"""Check duplicate detection independently of the external archive."""
import pytest

from experiments.every_path.wider_queue import reconcile


@pytest.mark.parametrize("first", [True, False])
@pytest.mark.parametrize("second", [True, False])
def test_reject_duplicate_open_route(first, second):
    rows = [{"route": "a", "settle": "open", "any_finish": marked}
            for marked in (first, second)]
    with pytest.raises(ValueError, match="duplicate route"):
        list(reconcile(rows, {"a"}, str))
