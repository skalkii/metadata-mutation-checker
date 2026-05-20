"""XMP key normalization helpers shared between the extractor and the rules.

XMP keys arrive in two forms depending on the library:
- pikepdf: ``{http://purl.org/dc/elements/1.1/}creator``  (URI-expanded)
- prefixed: ``dc:creator``

Both forms should resolve to the same local name when filtering for known
fields like ``creator`` or ``createdate``.
"""

from __future__ import annotations

from typing import Any


def xmp_local_name(key: str) -> str:
    """Return the lowercase local-name portion of an XMP key.

    >>> xmp_local_name("{http://purl.org/dc/elements/1.1/}creator")
    'creator'
    >>> xmp_local_name("dc:CreateDate")
    'createdate'
    """
    return key.rsplit("}", 1)[-1].split(":")[-1].lower()


def xmp_first_value(value: Any) -> str | None:
    """Coerce an XMP value (string or list/tuple) to a stripped string or None."""
    if not value:
        return None
    if isinstance(value, (list, tuple)):
        if not value:
            return None
        return str(value[0]).strip() or None
    return str(value).strip() or None
