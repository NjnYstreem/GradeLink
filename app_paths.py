"""Resource paths for portable source and packaged Windows deployments."""
import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, 'frozen', False))
RESOURCE_DIR = Path(__file__).resolve().parent
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else RESOURCE_DIR
# Source mode retains the existing portable calibration and configuration.
DATA_DIR = (Path(os.environ.get('LOCALAPPDATA') or Path.home()) / 'GradeLink' / 'data') if FROZEN else APP_DIR
VERSION = '1.0.1'

def ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR

def setup_windows_dpi():
    """Set DPI awareness before creating a Tk window, if supported by Windows."""
    if os.name != 'nt':
        return
    try:
        import ctypes
        if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except (AttributeError,OSError):
        pass
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError,OSError):
        pass
