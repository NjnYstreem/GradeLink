"""ADB USB transport. No ADB installation or network debugging is performed."""
import os, shutil, subprocess
from pathlib import Path
from app_paths import APP_DIR, DATA_DIR
PORT='tcp:8767'

def find_adb():
    candidates=[APP_DIR/'platform-tools'/'adb.exe',APP_DIR/'adb.exe',DATA_DIR/'platform-tools'/'adb.exe']
    for key in ('ANDROID_HOME','ANDROID_SDK_ROOT'):
        if os.environ.get(key): candidates.append(Path(os.environ[key])/'platform-tools'/'adb.exe')
    if os.environ.get('LOCALAPPDATA'): candidates.append(Path(os.environ['LOCALAPPDATA'])/'Android'/'Sdk'/'platform-tools'/'adb.exe')
    for p in candidates:
        if p.is_file(): return str(p)
    return shutil.which('adb.exe') or shutil.which('adb')

def run(adb,*args):
    try:
        p=subprocess.run([adb,*args],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=12,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    except subprocess.TimeoutExpired: raise RuntimeError('ADB timed out. Unlock the phone, accept USB debugging, and retry.')
    except OSError as e: raise RuntimeError('Could not run adb: '+str(e))
    if p.returncode:
        msg=(p.stderr or p.stdout).strip()
        if 'unauthorized' in msg.lower(): raise RuntimeError('Phone not authorized. Unlock it and accept the USB debugging prompt.')
        if 'more than one' in msg.lower(): raise RuntimeError('Connect only one Android device by USB, then retry.')
        if 'no devices' in msg.lower() or 'no device' in msg.lower(): raise RuntimeError('No USB device detected. Use a data cable, enable USB debugging and check the Android USB driver.')
        raise RuntimeError(msg or 'ADB command failed.')
    return p.stdout.strip()

def connect(adb,url):
    # -d explicitly targets a physical USB device, not a Wi-Fi target/emulator.
    state=run(adb,'-d','get-state')
    if state!='device': raise RuntimeError('Phone is not ready: '+state)
    serial=run(adb,'-d','get-serialno')
    target=('-s',serial)
    existing=run(adb,*target,'reverse','--list')
    mappings=[line.split()[-2:] for line in existing.splitlines() if len(line.split())>=2]
    for source,dest in mappings:
        if source==PORT and dest!=PORT: raise RuntimeError('USB port 8767 is already forwarded to another service. Remove that mapping before retrying.')
    if [PORT,PORT] not in mappings: run(adb,*target,'reverse','--no-rebind',PORT,PORT)
    # URL is generated internally from localhost and URL-safe random token.
    try:
        run(adb,*target,'shell','am','start','-a','android.intent.action.VIEW','-d',url)
    except RuntimeError:
        return 'USB connected. Browser did not open automatically; copy the pairing link on the PC and open it on your phone.'
    return 'USB connected. Phone browser opened. If needed, use Copy link to open the full pairing link on your phone.'
