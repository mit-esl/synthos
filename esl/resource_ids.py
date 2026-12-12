"""Stable UUIDv4 keys; encode resource identifiers at the API boundary."""

import base64
import re
import uuid

from django.db import models


def _validate_prefix(prefix: str) -> None:
    if re.fullmatch(r"[a-z]+", prefix) is None:
        raise ValueError(
            "Resource ID prefixes require lowercase ASCII letters"
        )


def encode_resource_id(value: uuid.UUID, *, prefix: str) -> str:
    _validate_prefix(prefix)
    if value.version != 4:
        raise ValueError("Expected an RFC UUIDv4")
    payload = base64.b32encode(value.bytes).decode("ascii").lower().rstrip("=")
    return f"{prefix}-{payload}"


def decode_resource_id(value: str, *, prefix: str) -> uuid.UUID:
    _validate_prefix(prefix)
    match = re.fullmatch(rf"{prefix}-([a-z2-7]{{26}})", value)
    if match is None:
        raise ValueError("Invalid resource ID")
    payload = match.group(1)
    result = uuid.UUID(bytes=base64.b32decode(payload.upper() + "======"))
    if encode_resource_id(result, prefix=prefix) != value:
        raise ValueError("Invalid resource ID")
    return result


class ResourceIDField(models.UUIDField):
    """Keep native UUIDs in Python/SQL, with a stable prefix for wire IDs."""

    def __init__(self, *args, prefix: str, **kwargs):
        _validate_prefix(prefix)
        self.prefix = prefix
        kwargs.setdefault("default", uuid.uuid4)
        kwargs.setdefault("editable", False)
        kwargs.setdefault("primary_key", True)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs["prefix"] = self.prefix
        return name, path, args, kwargs
