"""Pytest fixtures shared across all test modules.

Test isolation: before any application module is imported, the database,
static media, and log locations are redirected into a disposable temporary
directory, and outbound network access is blocked so no test can reach a
real provider (cloud or a local Ollama instance).
"""
import atexit
import ipaddress
import shutil
import socket
import sys
import os
import tempfile
import pytest

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="cinematrix-tests-")
os.environ["CINEMATRIX_DB_PATH"] = os.path.join(_TEST_DATA_DIR, "storyboard.db")
os.environ["CINEMATRIX_STATIC_DIR"] = os.path.join(_TEST_DATA_DIR, "static")
os.environ["CINEMATRIX_LOGS_DIR"] = os.path.join(_TEST_DATA_DIR, "logs")
os.makedirs(os.environ["CINEMATRIX_STATIC_DIR"], exist_ok=True)


def _cleanup_test_data_dir():
    try:
        from database.models import engine  # type: ignore

        engine.dispose()
    except Exception:
        pass
    shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)


atexit.register(_cleanup_test_data_dir)


class NetworkAccessBlocked(RuntimeError):
    """Raised when a test attempts a real outbound network call."""


def _is_loopback_host(host) -> bool:
    if host is None:
        return True
    if isinstance(host, bytes):
        host = host.decode("utf-8", "ignore")
    host = str(host)
    if host in ("localhost", "testserver", ""):
        return True
    try:
        return ipaddress.ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex
_real_getaddrinfo = socket.getaddrinfo


def _guarded_connect(self, address):
    if self.family in (socket.AF_INET, socket.AF_INET6) and not _is_loopback_host(address[0]):
        raise NetworkAccessBlocked(f"Outbound network access blocked in tests: {address!r}")
    return _real_connect(self, address)


def _guarded_connect_ex(self, address):
    if self.family in (socket.AF_INET, socket.AF_INET6) and not _is_loopback_host(address[0]):
        raise NetworkAccessBlocked(f"Outbound network access blocked in tests: {address!r}")
    return _real_connect_ex(self, address)


def _guarded_getaddrinfo(host, *args, **kwargs):
    if not _is_loopback_host(host):
        raise NetworkAccessBlocked(f"DNS lookup blocked in tests: {host!r}")
    return _real_getaddrinfo(host, *args, **kwargs)


socket.socket.connect = _guarded_connect  # type: ignore[method-assign]
socket.socket.connect_ex = _guarded_connect_ex  # type: ignore[method-assign]
socket.getaddrinfo = _guarded_getaddrinfo  # type: ignore[assignment]

try:
    import httpx

    _real_client_send = httpx.Client.send

    def _guarded_client_send(self, request, *args, **kwargs):
        # Starlette's TestClient uses httpx.Client against the in-process "testserver".
        if request.url.host != "testserver":
            raise NetworkAccessBlocked(f"HTTP request blocked in tests: {request.url}")
        return _real_client_send(self, request, *args, **kwargs)

    async def _guarded_async_send(self, request, *args, **kwargs):
        # Provider adapters use AsyncClient; block all of them, including local Ollama.
        raise NetworkAccessBlocked(f"Async HTTP request blocked in tests: {request.url}")

    httpx.Client.send = _guarded_client_send  # type: ignore[method-assign]
    httpx.AsyncClient.send = _guarded_async_send  # type: ignore[method-assign]
except ImportError:  # pragma: no cover
    pass

# Ensure both project root and backend are on the path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)



@pytest.fixture
def sample_screenplay_text():
    return """FADE IN:

INT. POLICE STATION — INTERROGATION ROOM — NIGHT

DETECTIVE COLE (40s, weathered) sits across from a SUSPECT.

DETECTIVE COLE
Where were you on the night of the fourteenth?

SUSPECT
(nervous)
I was home. Alone.

DETECTIVE COLE
Nobody saw you.

EXT. ALLEY BEHIND STATION — NIGHT

Cole lights a cigarette. Stares at the wall. Thinking.

INT. POLICE STATION — DETECTIVE'S OFFICE — LATER

Cole pins photographs to a board. A pattern emerges.
"""


@pytest.fixture
def sample_fountain_text():
    return """Title: Test Film
Author: Test Author
Draft date: 2026-07-03

FADE IN:

INT. COFFEE SHOP - MORNING

SARAH (30s) reads a newspaper. Frowns.

SARAH
This can't be right.

She pulls out her phone.

EXT. CITY STREET - DAY

Sarah walks fast. Eyes forward.

FADE TO BLACK.
"""


@pytest.fixture
def sample_fdx_text():
    return """<?xml version="1.0" encoding="UTF-8"?>
<FinalDraft DocumentType="Script" Version="4">
  <Content>
    <Paragraph Type="Scene Heading">
      <Text>INT. OFFICE - DAY</Text>
    </Paragraph>
    <Paragraph Type="Action">
      <Text>JOHN sits at his desk, reviewing papers.</Text>
    </Paragraph>
    <Paragraph Type="Character">
      <Text>JOHN</Text>
    </Paragraph>
    <Paragraph Type="Dialogue">
      <Text>This changes everything.</Text>
    </Paragraph>
    <Paragraph Type="Scene Heading">
      <Text>EXT. PARKING LOT - NIGHT</Text>
    </Paragraph>
    <Paragraph Type="Action">
      <Text>John walks to his car. Checks over his shoulder.</Text>
    </Paragraph>
  </Content>
</FinalDraft>
"""


@pytest.fixture
def sample_stage_play_text():
    return """THE TEST PLAY
A Drama in Two Acts

ACT ONE

SCENE 1

[A bare stage. A table. Two chairs. ALICE and BOB sit across from each other.]

ALICE: You knew all along.

BOB: (carefully) I knew enough.

ALICE: That's not an answer.

ACT TWO

SCENE 1

[The same room. Hours later. The chairs have moved.]

BOB: She came back.

ALICE: I know. I let her in.
"""
