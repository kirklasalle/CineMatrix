#!/bin/sh
set -eu

cd "$(dirname "$0")"

PYTHON=
for candidate in python3.14 python3.13 python3.12; do
    if command -v "$candidate" >/dev/null 2>&1 \
        && "$candidate" -c 'import sys; sys.exit(0 if (3, 12) <= sys.version_info[:2] <= (3, 14) else 1)' \
        >/dev/null 2>&1; then
        PYTHON=$(command -v "$candidate")
        break
    fi
done

if [ -z "$PYTHON" ] && command -v python3 >/dev/null 2>&1 \
    && python3 -c 'import sys; sys.exit(0 if (3, 12) <= sys.version_info[:2] <= (3, 14) else 1)' \
    >/dev/null 2>&1; then
    PYTHON=$(command -v python3)
fi

if [ -z "$PYTHON" ]; then
    echo "[ERROR] CineMatrix Studio needs Python 3.12, 3.13, or 3.14." >&2
    echo "Install a supported version and run this script again." >&2
    exit 1
fi

VENV_PYTHON=".venv/bin/python"
if [ -x "$VENV_PYTHON" ]; then
    if ! "$VENV_PYTHON" -c 'import sys; sys.exit(0 if (3, 12) <= sys.version_info[:2] <= (3, 14) else 1)' \
        >/dev/null 2>&1; then
        echo "[ERROR] The existing .venv uses an unsupported Python version." >&2
        echo "Remove .venv and rerun this script with Python 3.12, 3.13, or 3.14." >&2
        exit 1
    fi
else
    echo "[1/3] Creating private Python environment in .venv ..."
    "$PYTHON" -m venv .venv
fi

"$VENV_PYTHON" --version

if ! cmp -s backend/requirements.txt .venv/requirements.installed.txt; then
    echo "[2/3] Installing CineMatrix dependencies ..."
    PIP_DISABLE_PIP_VERSION_CHECK=1 "$VENV_PYTHON" -m pip install -r backend/requirements.txt
    cp backend/requirements.txt .venv/requirements.installed.txt
fi

echo "[3/3] Launching CineMatrix Desktop Suite..."
exec "$VENV_PYTHON" desktop_launcher.py "$@"
