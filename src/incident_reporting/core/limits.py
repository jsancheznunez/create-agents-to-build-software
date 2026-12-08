"""Request-size constants read by the body-size middleware and the upload handler (contract 9.2)."""

BODY_CAP_DETAILS = 32 * 1024 * 1024
BODY_CAP_DEFAULT = 1 * 1024 * 1024
UPLOAD_TOTAL_CAP = 32 * 1024 * 1024
MAX_FILES_PER_REQUEST = 10
MAX_FIELDS_PER_REQUEST = 200
DETAILS_PATH = "/report/details"


def body_cap_for(path: str) -> int:
    """Return the largest POST body, in bytes, accepted for ``path``."""
    return BODY_CAP_DETAILS if path == DETAILS_PATH else BODY_CAP_DEFAULT
