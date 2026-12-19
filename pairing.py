"""Remember private, mode-specific pairing tokens outside the source tree."""
import os
import re
import secrets
import tempfile
from pathlib import Path

TOKEN_PATTERN = re.compile(rb'[A-Za-z0-9_-]{32}')

def token_path(mode, directory=None):
    if mode not in ('usb', 'wifi'):
        raise ValueError('Unknown pairing mode.')
    if directory is None:
        local = os.environ.get('LOCALAPPDATA')
        directory = (Path(local) / 'GradeLink' if local else Path.home() / '.gradelink') / 'pairing'
    return Path(directory) / (mode + '.key')

def rotate_token(path):
    """Persist a fresh random token atomically before returning it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(24)
    fd, temp = tempfile.mkstemp(prefix=path.name + '.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(token.encode('ascii'))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass
    return token

def load_or_create_token(path):
    """Reuse a valid token, or create one if missing/corrupt."""
    path = Path(path)
    try:
        with path.open('rb') as handle:
            raw = handle.read(33)
    except FileNotFoundError:
        return rotate_token(path)
    if TOKEN_PATTERN.fullmatch(raw):
        return raw.decode('ascii')
    return rotate_token(path)
