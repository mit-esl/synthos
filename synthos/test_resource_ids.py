from uuid import uuid4

import pytest

from .resource_ids import decode_resource_id, encode_resource_id


def test_resource_ids_round_trip_only_for_the_expected_resource_type():
    key = uuid4()
    identifier = encode_resource_id(key, prefix="entry")
    assert decode_resource_id(identifier, prefix="entry") == key
    with pytest.raises(ValueError, match="Invalid resource ID"):
        decode_resource_id(identifier, prefix="site")
    with pytest.raises(ValueError, match="Invalid resource ID"):
        decode_resource_id(str(key), prefix="entry")
