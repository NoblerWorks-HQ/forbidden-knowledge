"""Shared helpers: the build scripts live in scripts/ and import each other by bare name."""
import json
import pathlib
import sys

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))


class FakeFetch:
    """A stand-in for build_data.fetch: name -> bytes from a dict (str/dict/list values are encoded),
    or a callable(name) for names generated on the fly. Records every name asked for."""

    def __init__(self, files=None, fallback=None):
        self.files = dict(files or {})
        self.fallback = fallback
        self.calls = []

    def __call__(self, name):
        self.calls.append(name)
        if name in self.files:
            v = self.files[name]
        elif self.fallback:
            v = self.fallback(name)
        else:
            raise KeyError(name)
        if isinstance(v, (dict, list)):
            v = json.dumps(v)
        return v.encode() if isinstance(v, str) else v


@pytest.fixture
def fake_fetch():
    return FakeFetch
