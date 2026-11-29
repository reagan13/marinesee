"""Content bindings and write-once experiment records."""

import hashlib
import json


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def encode(record):
    return (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def read_record(path):
    return json.loads(path.read_bytes())


def write_record(path, record):
    with path.open("xb") as output:
        output.write(encode(record))
