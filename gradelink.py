"""GradeLink Windows companion. Python 3.10+; optional preview dependencies."""
import ctypes as C
from ctypes import wintypes as W
import http.server, json, os, secrets, socket, threading, time, tkinter as tk, math, argparse, queue, ipaddress
import gradelink_usb as usb
from pairing import token_path, load_or_create_token, rotate_token
from workspace import Workspace, PAGES
import io, struct, subprocess
from tkinter import filedialog
from tkinter import ttk, messagebox
from pathlib import Path
from app_paths import APP_DIR, RESOURCE_DIR, DATA_DIR, FROZEN, VERSION, ensure_data_dir, setup_windows_dpi

CONFIG = DATA_DIR / 'calibration.json'
CONTROLS = {'lift':'Lift color wheel','gamma':'Gamma color wheel','gain':'Gain color wheel','offset':'Offset color wheel', 'lift_level':'Lift master dial','gamma_level':'Gamma master dial','gain_level':'Gain master dial','offset_level':'Offset master dial','contrast':'Contrast value','saturation':'Saturation value','temp':'Temperature value','tint':'Tint value','pivot':'Pivot value','colorboost':'Color Boost value','midtone':'Midtone Detail value','shadows':'Shadows value','highlights':'Highlights value','hue':'Hue value','lumamix':'Luma Mix value'}
WHEELS = {'lift','gamma','gain','offset'}
ADJUSTMENTS = set(CONTROLS) - WHEELS - {k+'_level' for k in WHEELS}
RESET_TARGETS = {k: 'Reset '+CONTROLS[k]+' — hover '+('small reset arrow (resets wheel + master)' if k in WHEELS else 'parameter NAME (not number)') for k in CONTROLS if k in WHEELS or k in ADJUSTMENTS}
CONTROLS.update({'reset_'+k:v for k,v in RESET_TARGETS.items()})
# Local shortcut configuration. Remote clients can only invoke named actions.
SHORTCUTS = [('play', 'Play / pause', 'Space', 'Playback'), ('reverse', 'Play reverse', 'J', 'Playback'), ('pause', 'Stop playback', 'K', 'Playback'), ('forward', 'Play forward', 'L', 'Playback'), ('prev_frame', 'Previous frame', 'Left', 'Playback'), ('next_frame', 'Next frame', 'Right', 'Playback'), ('prev_edit', 'Previous edit / clip', 'Up', 'Playback'), ('next_edit', 'Next edit / clip', 'Down', 'Playback'), ('start', 'Timeline start', 'Home', 'Playback'), ('end', 'Timeline end', 'End', 'Playback'), ('mark_in', 'Mark in', 'I', 'Playback'), ('mark_out', 'Mark out', 'O', 'Playback'), ('marker', 'Add marker', 'M', 'Playback'), ('split', 'Split at playhead', 'Ctrl+Backslash', 'Edit'), ('select', 'Selection tool', 'A', 'Edit'), ('blade', 'Blade tool', 'B', 'Edit'), ('trim', 'Trim tool', 'T', 'Edit'), ('snap', 'Toggle snapping', 'N', 'Edit'), ('trim_start', 'Trim start to playhead', 'Shift+LeftBracket', 'Edit'), ('trim_end', 'Trim end to playhead', 'Shift+RightBracket', 'Edit'), ('insert', 'Insert edit', 'F9', 'Edit'), ('overwrite', 'Overwrite edit', 'F10', 'Edit'), ('replace', 'Replace edit', 'F11', 'Edit'), ('on_top', 'Place on top', 'F12', 'Edit'), ('cut', 'Cut selection', 'Ctrl+X', 'Edit'), ('copy', 'Copy selection', 'Ctrl+C', 'Edit'), ('paste', 'Paste', 'Ctrl+V', 'Edit'), ('ripple_cut', 'Ripple cut', 'Ctrl+Shift+X', 'Edit'), ('delete', 'Delete / leave gap', 'Backspace', 'Edit'), ('ripple_delete', 'Ripple delete', 'Shift+Backspace', 'Edit'), ('zoom_in', 'Timeline zoom in', 'Ctrl+Equals', 'Edit'), ('zoom_out', 'Timeline zoom out', 'Ctrl+Minus', 'Edit'), ('zoom_fit', 'Fit timeline', 'Shift+Z', 'Edit'), ('undo', 'Undo', 'Ctrl+Z', 'General'), ('redo', 'Redo', 'Ctrl+Shift+Z', 'General'), ('save', 'Save project', 'Ctrl+S', 'General'), ('keyboard', 'Keyboard customization', 'Ctrl+Alt+K', 'General'), ('serial', 'Add serial node', 'Alt+S', 'Color'), ('serial_before', 'Serial before', 'Shift+S', 'Color'), ('parallel', 'Parallel node', 'Alt+P', 'Color'), ('layer', 'Layer node', 'Alt+L', 'Color'), ('node_end', 'Append node', 'Alt+K', 'Color'), ('bypass', 'Bypass all grades / Fusion', 'Shift+D', 'Color'), ('still', 'Grab still', 'Ctrl+Alt+G', 'Color'), ('media', 'Media page', 'Shift+2', 'Pages'), ('cut_page', 'Cut page', 'Shift+3', 'Pages'), ('edit_page', 'Edit page', 'Shift+4', 'Pages'), ('fusion', 'Fusion page', 'Shift+5', 'Pages'), ('color_page', 'Color page', 'Shift+6', 'Pages'), ('fairlight', 'Fairlight page', 'Shift+7', 'Pages'), ('deliver', 'Deliver page', 'Shift+8', 'Pages')]
# Additional commands intentionally require assignment in Resolve first.
SHORTCUTS += [('node_prev','Previous node','','Color'),('node_next','Next node','','Color'),('node_toggle','Enable / disable selected node','','Color'),('clip_prev','Previous color clip','','Color'),('clip_next','Next color clip','','Color')]
KEY_NAMES = {'CTRL':0x11,'ALT':0x12,'SHIFT':0x10,'SPACE':0x20,'LEFT':0x25,'UP':0x26,'RIGHT':0x27,'DOWN':0x28,'HOME':0x24,'END':0x23,'EQUALS':0xBB,'MINUS':0xBD,'BACKSLASH':0xDC,'LEFTBRACKET':0xDB,'RIGHTBRACKET':0xDD,'DELETE':0x2E,'BACKSPACE':0x08,'ENTER':0x0D,'TAB':0x09}
KEY_NAMES.update({chr(i):i for i in range(65,91)})
KEY_NAMES.update({str(i):48+i for i in range(10)})
KEY_NAMES.update({f'F{i}':0x6F+i for i in range(1,13)})
def parse_combo(value):
    if not isinstance(value,str): raise ValueError('Use a key name such as Ctrl+B.')
    parts=[v.strip().upper() for v in value.split('+')]
    if not 1<=len(parts)<=4 or len(set(parts))!=len(parts) or any(v not in KEY_NAMES for v in parts): raise ValueError('Invalid shortcut: '+value)
    if any(v not in ('CTRL','ALT','SHIFT') for v in parts[:-1]) or parts[-1] in ('CTRL','ALT','SHIFT'): raise ValueError('Use modifiers before one main key.')
    return tuple(KEY_NAMES[v] for v in parts)

def load_shortcuts():
    values={r[0]:r[2] for r in SHORTCUTS}
    path=DATA_DIR/'shortcuts.json'
    if path.exists():
        try:
            overrides=json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(overrides,dict): raise ValueError('Expected an object')
            for key,value in overrides.items():
                if key not in values: raise ValueError('Unknown shortcut: '+key)
                if not isinstance(value,str): raise ValueError('Invalid shortcut value: '+key)
                if value: parse_combo(value)
                values[key]=value
        except (OSError,ValueError,TypeError) as exc:
            values={r[0]:r[2] for r in SHORTCUTS}; return values,{k:parse_combo(v) for k,v in values.items() if v},str(exc)
    return values,{k:parse_combo(v) for k,v in values.items() if v},None

class Win:
    def __init__(self):
        self.u=C.WinDLL('user32',use_last_error=True); self.k=C.WinDLL('kernel32',use_last_error=True)
        self.u.GetForegroundWindow.restype=W.HWND
        self.u.GetWindowRect.argtypes=[W.HWND,C.POINTER(W.RECT)]
        self.u.GetWindowRect.restype=W.BOOL
        self.u.GetAsyncKeyState.argtypes=[C.c_int]; self.u.GetAsyncKeyState.restype=C.c_short
        self.u.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)]
        self.k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; self.k.OpenProcess.restype=W.HANDLE
        self.k.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)]
        self.k.CloseHandle.argtypes=[W.HANDLE]
        try: self.u.SetProcessDpiAwarenessContext(C.c_void_p(-4))
        except Exception: self.u.SetProcessDPIAware()
    def focused(self):
        hwnd=self.u.GetForegroundWindow(); pid=W.DWORD()
        if not hwnd: return False
        self.u.GetWindowThreadProcessId(hwnd,C.byref(pid))
        h=self.k.OpenProcess(0x1000,False,pid.value)
        if not h: return False
        try:
            buf=C.create_unicode_buffer(1024); size=W.DWORD(len(buf))
            return bool(self.k.QueryFullProcessImageNameW(h,0,buf,C.byref(size))) and os.path.basename(buf.value).lower()=='resolve.exe'
        finally: self.k.CloseHandle(h)
    def layout(self):
        if not self.focused(): return None
        r=W.RECT(); hwnd=self.u.GetForegroundWindow()
        if not self.u.GetWindowRect(hwnd,C.byref(r)): return None
        return [r.left,r.top,r.right,r.bottom]
    def held(self,key): return bool(self.u.GetAsyncKeyState(key)&0x8000)
    def pos(self):
        p=W.POINT(); self.u.GetCursorPos(C.byref(p)); return p.x,p.y
    def move(self,x,y): self.u.SetCursorPos(int(x),int(y))
    def relative(self,dx,dy): self.u.mouse_event(1,int(dx),int(dy),0,0)
    def down(self): self.u.mouse_event(2,0,0,0,0)
    def up(self): self.u.mouse_event(4,0,0,0,0)
    def key(self,k):
        try:
            for v in k: self.u.keybd_event(v,self.u.MapVirtualKeyW(v,0),1 if v in (0x21,0x22,0x23,0x24,0x25,0x26,0x27,0x28,0x2D,0x2E) else 0,0)
        finally:
            for v in reversed(k): self.u.keybd_event(v,self.u.MapVirtualKeyW(v,0),2 | (1 if v in (0x21,0x22,0x23,0x24,0x25,0x26,0x27,0x28,0x2D,0x2E) else 0),0)
    def clamp(self,x,y):
        l,t,w,h=[self.u.GetSystemMetrics(i) for i in (76,77,78,79)]
        return max(l,min(l+w-1,x)),max(t,min(t+h-1,y))

class Controller:
    def __init__(self,win):
        self.win=win; self.lock=threading.RLock(); self.active=None; self.enabled=False
        self.key_labels,self.keys,self.key_error=load_shortcuts(); self.last_key=0
        self.profiles={'Default': {'points':{},'layout':None}}; self.profile='Default'; self.config_error=None
        try:
            data=json.loads(CONFIG.read_text())
            if data.get('version')==2:
                for name, profile in data['profiles'].items():
                    if not isinstance(name,str) or not isinstance(profile,dict): continue
                    try: self.profiles[name]=validated_profile(profile)
                    except ValueError: self.config_error='Some calibration profiles are invalid; skipped them. Back up calibration.json before remapping.'
                if data.get('selected') in self.profiles: self.profile=data['selected']
        except FileNotFoundError: pass
        except (OSError,ValueError,AttributeError,TypeError,KeyError): self.config_error='Calibration could not be read. Back up calibration.json before remapping.'
    @property
    def points(self): return self.profiles[self.profile]['points']
    @property
    def layout(self): return self.profiles[self.profile]['layout']
    def save(self):
        tmp=CONFIG.with_suffix('.tmp'); tmp.write_text(json.dumps({'version':2,'selected':self.profile,'profiles':self.profiles},indent=2)); tmp.replace(CONFIG)
    def release(self,restore=True):
        if self.active:
            a=self.active; self.active=None; self.win.up()
            if restore and self.win.focused() and self.win.pos()==a['lastpos']: self.win.move(*a['original'])
    def safe_layout(self): return self.layout is not None and self.win.layout()==self.layout
    def watchdog(self):
        while True:
            time.sleep(.08)
            self.check_watchdog()
    def check_watchdog(self):
        with self.lock:
            if not self.active: return
            if self.win.held(0x1B): self.release(False)
            if self.active and (not self.enabled or not self.safe_layout() or time.monotonic()-self.active['last']>1.25 or (self.active['name'] in WHEELS and self.win.pos()!=self.active['lastpos'])): self.release(False)
    def status(self):
        layout=self.win.layout(); return {'mapped':[k for k in self.points if not k.startswith('reset_')],'resets':[k[6:] for k in self.points if k.startswith('reset_')],'focused':layout is not None,'layout_ok':self.layout is not None and layout==self.layout,'enabled':self.enabled,'profile':self.profile,'busy':bool(self.active),'shortcuts':self.key_labels}
    def event(self,d):
        if not isinstance(d,dict): raise ValueError('Invalid request')
        with self.lock:
            op=d.get('op'); gid=d.get('id'); name=d.get('control')
            if op=='stop': self.enabled=False; self.release(); return
            if op=='end':
                if self.active and self.active['id']==gid: self.release()
                return
            if not self.enabled or not self.win.focused():
                self.release(False); raise ValueError('Enable on PC and focus Resolve Color page.')
            if op=='jog':
                count=d.get('count')
                if type(count)!=int or not 1<=abs(count)<=6 or self.active: raise ValueError('Invalid jog movement.')
                key='next_frame' if count>0 else 'prev_frame'
                if key not in self.keys: raise ValueError('Assign frame shortcuts on PC.')
                if time.monotonic()-self.last_key<.045: raise ValueError('Slow down jog movement.')
                for i in range(abs(count)):
                    if not self.enabled or not self.win.focused() or self.win.held(1) or any(self.win.held(k) for k in (0x11,0x12,0x10,0x5B,0x5C,0x1B)):
                        raise ValueError('Jog stopped: focus Resolve and release PC controls.')
                    self.win.key(self.keys[key]); self.last_key=time.monotonic()
                    if i+1<abs(count): time.sleep(.045)
                return
            if op=='key':
                if not isinstance(name,str) or name not in self.keys or self.active: raise ValueError('Shortcut unavailable.')
                if self.win.held(1) or any(self.win.held(k) for k in (0x11,0x12,0x10,0x5B,0x5C)): raise ValueError('Release PC mouse and modifier keys first.')
                if time.monotonic()-self.last_key<.045: raise ValueError('Slow down shortcut presses.')
                if not self.win.focused(): raise ValueError('Focus Resolve first.')
                self.win.key(self.keys[name]); self.last_key=time.monotonic(); return
            if not self.safe_layout(): self.release(False); raise ValueError('Resolve window changed. Restore layout or recalibrate.')
            if op=='reset':
                if not isinstance(name,str) or name not in RESET_TARGETS or 'reset_'+name not in self.points: raise ValueError('Map this reset target on PC first.')
                if self.active or self.win.held(1) or any(self.win.held(k) for k in (0x11,0x12,0x10)): raise ValueError('Release PC mouse and modifier keys first.')
                original=self.win.pos(); p=self.points['reset_'+name]; self.win.move(*p)
                try:
                    for _ in range(1 if name in WHEELS else 2):
                        if not self.safe_layout(): raise ValueError('Resolve lost focus.')
                        self.win.down(); self.win.up()
                        if name not in WHEELS: time.sleep(.07)
                finally:
                    if self.safe_layout() and self.win.pos()==tuple(p): self.win.move(*original)
                return
            if not isinstance(gid,str) or not 1<=len(gid)<=80: raise ValueError('Invalid gesture')
            if op=='start':
                if not isinstance(name,str) or (name not in self.points or name.startswith('reset_')): raise ValueError('Calibrate this control on PC first.')
                if self.active or self.win.held(1) or any(self.win.held(k) for k in (0x11,0x12,0x10,0x5B,0x5C)): raise ValueError('Mouse is busy. Release PC mouse and modifiers.')
                p=self.points[name]; original=self.win.pos(); self.win.move(*p)
                if not self.safe_layout(): raise ValueError('Resolve lost focus.')
                self.win.down(); self.active={'id':gid,'name':name,'original':original,'x':float(p[0]),'y':float(p[1]),'lastpos':self.win.pos(),'last':time.monotonic(),'fraction':0.0}; return
            if not self.active or self.active['id']!=gid: raise ValueError('Gesture expired; touch again.')
            a=self.active
            if a['name'] in WHEELS and self.win.pos()!=a['lastpos']: self.release(False); raise ValueError('PC mouse moved; gesture cancelled.')
            a['last']=time.monotonic()
            if op=='ping': return
            if op!='move': raise ValueError('Unknown action')
            dx,dy=d.get('dx',0),d.get('dy',0)
            if any(type(v) not in (int,float) or not -200<=v<=200 for v in (dx,dy)): raise ValueError('Invalid motion')
            if a['name'] not in WHEELS:
                # Resolve numeric scrub fields may recenter the cursor while dragging.
                # Relative mouse motion avoids fighting the recentering and screen edges.
                a['fraction']+=dx; step=math.trunc(a['fraction']); a['fraction']-=step
                if step: self.win.relative(step,0)
                a['lastpos']=self.win.pos(); return
            # Preserve fractional motion in precision mode.
            a['x'],a['y']=self.win.clamp(a['x']+dx,a['y']+dy)
            self.win.move(round(a['x']),round(a['y'])); a['lastpos']=self.win.pos()

def validated_profile(data):
    if not isinstance(data,dict): raise ValueError('Invalid calibration profile.')
    points=data.get('points'); layout=data.get('layout')
    if not isinstance(points,dict) or len(points)>len(CONTROLS): raise ValueError('Invalid calibration points.')
    if layout is None and not points: return {'layout':None,'points':{}}
    if not isinstance(layout,list) or len(layout)!=4 or any(type(v)!=int or abs(v)>100000 for v in layout) or layout[0]>=layout[2] or layout[1]>=layout[3]:
        raise ValueError('Invalid window bounds.')
    for k,v in points.items():
        if k not in CONTROLS or not isinstance(v,list) or len(v)!=2 or any(type(n)!=int for n in v) or not (layout[0]<=v[0]<layout[2] and layout[1]<=v[1]<layout[3]):
            raise ValueError('Invalid mapping: '+str(k))
    return {'layout':layout,'points':points}

def local_ip():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try: s.connect(('192.0.2.1',80)); return s.getsockname()[0]
    except OSError: return '127.0.0.1'
    finally: s.close()

LAN_RANGES=tuple(ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
def lan_address(address):
    try: address=ipaddress.IPv4Address(address)
    except (ValueError,TypeError): return False
    return any(address in n for n in LAN_RANGES)

def wifi_candidates():
    """Prefer connected physical LAN adapters, but permit manual entry."""
    command = ("Get-NetIPConfiguration | ForEach-Object { "
               "$n=$_; foreach($a in $n.IPv4Address){ "
               "[pscustomobject]@{Alias=$n.InterfaceAlias; IP=$a.IPAddress; "
               "Gateway=[bool]$n.IPv4DefaultGateway; Prefix=[int]$a.PrefixLength; Profile=[string]$n.NetProfile.NetworkCategory} } } "
               "| ConvertTo-Json -Compress")
    candidates=[]
    try:
        proc=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if proc.returncode==0 and proc.stdout.strip():
            rows=json.loads(proc.stdout)
            if isinstance(rows,dict): rows=[rows]
            for row in rows:
                address=ipaddress.IPv4Address(row['IP'])
                if not lan_address(address): continue
                prefix=int(row['Prefix'])
                if not 1<=prefix<=30: continue
                candidates.append((str(address),str(row['Alias']),str(row.get('Profile') or 'Unknown'),bool(row.get('Gateway')),prefix))
    except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired): pass
    candidates.sort(key=lambda r:(not r[3],r[2]!='Private'))
    return candidates

PREVIEW_MODES = {'low':(480,270,12,55), 'high':(1280,720,30,75), 'full':(1920,1080,60,85)}

class Preview:
    """Single-client, on-demand stream of the explicitly mapped viewer region."""
    def __init__(self,win,workspace):
        self.win=win; self.workspace=workspace; self.lock=threading.Lock(); self.enabled=False; self.generation=0; self.capture_lock=threading.Lock()
    def stop(self):
        with self.lock: self.enabled=False; self.generation+=1
    def enable(self):
        with self.lock: self.enabled=True; self.generation+=1
    def configure(self,page,box,layout,hwnd):
        self.workspace.set_region(page,box,layout); self.enable()
    def current(self):
        with self.lock: enabled,generation=self.enabled,self.generation
        page=self.workspace.current()
        if not enabled or page is None: return None,generation
        with self.workspace.lock: saved=self.workspace.regions.get(page)
        if not saved or tuple(self.win.layout() or ())!=saved[1]: return None,generation
        return (*saved,self.win.u.GetForegroundWindow(),page),generation
    def valid(self,region,generation):
        with self.lock:
            if self.generation!=generation or not self.enabled: return False
        box,layout,hwnd,page=region
        return self.workspace.current()==page and self.win.focused() and tuple(self.win.layout() or ())==layout and self.win.u.GetForegroundWindow()==hwnd
    @staticmethod
    def encode(image,quality):
        from PIL import Image
        long_side,short_side,fps,jpeg_quality=PREVIEW_MODES[quality]
        bounds=(short_side,long_side) if image.height>image.width else (long_side,short_side)
        image.thumbnail(bounds,Image.Resampling.BILINEAR)
        if image.mode!='RGB': image=image.convert('RGB')
        out=io.BytesIO(); image.save(out,'JPEG',quality=jpeg_quality,subsampling=0 if quality=='full' else 2)
        return out.getvalue()
    def capture(self,box,quality,sct=None):
        from PIL import Image, ImageGrab
        if sct is not None:
            shot=sct.grab(box)
            image=Image.frombytes('RGB',shot.size,bytes(shot.bgra),'raw','BGRX')
        else:
            image=ImageGrab.grab(bbox=box,all_screens=True,include_layered_windows=False)
        return self.encode(image,quality)
    def snapshot(self,quality):
        if not self.capture_lock.acquire(blocking=False): return 429,{'error':'Preview busy. Close the other preview.'}
        try:
            region,generation=self.current()
            if region is None: return 409,{'error':'Enable saved preview on PC and learn/map the current workspace.'}
            if not self.valid(region,generation): return 409,{'error':'Focus the mapped Resolve window.'}
            data=self.capture(region[0],quality)
            if not self.valid(region,generation): return 409,{'error':'Preview paused.'}
            return 200,data
        except ImportError: return 503,{'error':'Preview support missing. Reinstall the full build or run Enable_Preview.bat in source mode.'}
        except Exception: return 503,{'error':'Viewer capture failed. Check the mapped region.'}
        finally: self.capture_lock.release()


class Server(http.server.ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=True
    request_queue_size=16
    def __init__(self, address, handler, allowed_network=None):
        self.allowed_network=allowed_network or ipaddress.IPv4Network('127.0.0.0/8')
        self._slots=threading.BoundedSemaphore(24)
        super().__init__(address,handler)
    def verify_request(self, request, client_address):
        try:
            peer=ipaddress.IPv4Address(client_address[0])
            return peer in self.allowed_network and (peer.is_loopback if self.server_address[0]=='127.0.0.1' else lan_address(peer))
        except ValueError: return False
    def process_request(self, request, client_address):
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request); return
        try: super().process_request(request,client_address)
        except BaseException:
            self._slots.release(); raise
    def process_request_thread(self, request, client_address):
        try: super().process_request_thread(request,client_address)
        finally: self._slots.release()
    def get_request(self):
        sock,addr=super().get_request(); sock.settimeout(5); sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1); return sock,addr

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(self,*args): pass
    def reply(self,status,body,typ='application/json'):
        if not isinstance(body,bytes): body=json.dumps(body).encode()
        self.send_response(status); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data: blob:; frame-ancestors 'none'"); self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError): pass
    def valid_host(self):
        ip,port=self.server.server_address
        names={f'{ip}:{port}'}
        if ip=='127.0.0.1': names.add(f'localhost:{port}')
        return len(self.headers.get_all('Host',[]))==1 and self.headers.get('Host','').strip().lower() in names
    def authorized(self): return secrets.compare_digest(self.headers.get('X-GradeLink-Token','').encode(),self.server.token.encode())
    def stream_preview(self,quality):
        preview=self.server.preview
        if not self.authorized(): self.reply(403,{'error':'Not paired.'}); return
        if not preview.capture_lock.acquire(blocking=False): self.reply(429,{'error':'Preview busy. Close another preview or wait.'}); return
        sct=None; started=False
        try:
            self.server.workspace.note_activity()
            region,generation=preview.current()
            if region is None: self.reply(409,{'error':'Enable saved preview on PC and learn/map the current workspace.'}); return
            if not preview.valid(region,generation): self.reply(409,{'error':'Focus the mapped Resolve window.'}); return
            try:
                import mss
                sct=mss.mss()
            except Exception: sct=None  # Pillow fallback
            interval=1/PREVIEW_MODES[quality][2]
            last_activity=0
            while self.authorized() and preview.valid(region,generation):
                start=time.monotonic()
                if start-last_activity>=1: self.server.workspace.note_activity(); last_activity=start
                try: data=preview.capture(region[0],quality,sct)
                except Exception:
                    if sct is None: raise
                    sct.close(); sct=None
                    data=preview.capture(region[0],quality)
                if not self.authorized() or not preview.valid(region,generation): break
                if len(data)>8*1024*1024: raise ValueError('Preview frame too large')
                if not started:
                    self.close_connection=True
                    self.send_response(200); self.send_header('Content-Type','application/octet-stream'); self.send_header('Cache-Control','no-store, no-transform'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Connection','close'); self.end_headers(); started=True
                    self.connection.settimeout(1.5)
                self.wfile.write(struct.pack('!I',len(data))+data)
                time.sleep(max(0,interval-(time.monotonic()-start)))
            if not started: self.reply(409,{'error':'Preview paused. Focus Resolve.'})
        except (OSError,TimeoutError): self.close_connection=True
        except Exception:
            if not started: self.reply(503,{'error':'Capture failed. Check the mapped viewer and preview dependencies.'})
        finally:
            if sct is not None:
                try: sct.close()
                except Exception: pass
            preview.capture_lock.release()
            if started: self.close_connection=True
    def do_GET(self):
        if not self.valid_host(): self.close_connection=True; self.reply(403,{'error':'Open the actual PC pairing address.'}); return
        if self.path=='/health': self.reply(200,{'service':'GradeLink','version':VERSION}); return
        if self.path=='/': self.reply(200,(RESOURCE_DIR/'panel.html').read_bytes(),'text/html; charset=utf-8'); return
        if self.path in tuple('/preview-stream?quality='+q for q in PREVIEW_MODES):
            self.stream_preview(self.path.rsplit('=',1)[1]); return
        if self.path in tuple('/preview?quality='+q for q in PREVIEW_MODES):
            if not self.authorized(): self.reply(403,{'error':'Not paired.'}); return
            self.server.workspace.note_activity()
            code,body=self.server.preview.snapshot(self.path.rsplit('=',1)[1])
            if not self.authorized(): self.reply(403,{'error':'Pair again.'}); return
            self.reply(code,body,'image/jpeg' if code==200 else 'application/json'); return
        if self.path=='/status':
            with self.server.ctrl.lock:
                authorized=self.authorized()
                if authorized:
                    self.server.workspace.note_activity()
                    data={**self.server.ctrl.status(),**self.server.workspace.status()}
            if authorized: self.reply(200,data); return
            self.reply(403,{'error':'Not paired. Open the current PC pairing link.'}); return
        self.reply(404,{'error':'Not found.'})
    def do_POST(self):
        origin=self.headers.get('Origin')
        if not self.valid_host() or (origin is not None and origin!='http://'+self.headers.get('Host','').strip().lower()):
            self.close_connection=True; self.reply(403,{'error':'Open the PC pairing link directly.'}); return
        if self.path!='/event' or not self.authorized(): self.close_connection=True; self.reply(403,{'error':'Pair using the PC link.'}); return
        try:
            if self.headers.get_content_type()!='application/json' or self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:
                self.close_connection=True; raise ValueError('Expected a JSON request.')
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=2048: self.close_connection=True; raise ValueError('Invalid body')
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict): raise ValueError('Invalid event body')
            with self.server.ctrl.lock:
                if not self.authorized(): self.reply(403,{'error':'Pair again using the PC link.'}); return
                self.server.workspace.note_activity()
                if d.get('op') in ('start','reset') and self.server.workspace.current() not in (None,'color'): raise ValueError('Switch to the Color workspace first.')
                self.server.ctrl.event(d)
                if d.get('op')=='stop': self.server.preview.stop()
            self.reply(200,{'ok':True})
        except (ValueError,TypeError,OverflowError) as e: self.reply(400,{'error':str(e)})

class Desktop:
    def __init__(self,root,ctrl,server,ip):
        self.root=root; self.ctrl=ctrl; self.server=server; self.ip=ip; self.pending=False; self.batch=False; self.usb_mode=(ip=='127.0.0.1'); self.adb=usb.find_adb() if self.usb_mode else None; self.usb_results=queue.Queue(); self.usb_busy=False
        bg='#141619'; side='#191c21'; card='#202329'; edge='#32363e'; fg='#f3f3f4'; muted='#a3a8b1'; amber='#e9b36e'; green='#81c9a1'
        root.title('GradeLink '+VERSION+' • Desktop');
        try: root.iconbitmap(default=str(RESOURCE_DIR/'assets'/'gradelink.ico'))
        except tk.TclError: pass
        root.geometry(f'{min(1020,root.winfo_screenwidth()-40)}x{min(720,root.winfo_screenheight()-90)}'); root.minsize(840,620); root.configure(bg=bg)
        style=ttk.Style(root); style.theme_use('clam')
        style.configure('TFrame',background=bg); style.configure('TLabel',background=bg,foreground=fg); style.configure('TButton',background='#2b3038',foreground=fg,padding=8,borderwidth=0); style.map('TButton',background=[('active','#3b414b')]); style.configure('TCombobox',fieldbackground=card,background=card,foreground=fg,arrowcolor=muted,padding=5); style.map('TCombobox',fieldbackground=[('readonly',card)],foreground=[('readonly',fg)]); style.configure('TEntry',fieldbackground=card,foreground=fg,insertcolor=fg); style.configure('Vertical.TScrollbar',background=edge,troughcolor=card,arrowcolor=muted); root.option_add('*TCombobox*Listbox.background',card); root.option_add('*TCombobox*Listbox.foreground',fg)
        def frame(p,b=bg,**kw): return tk.Frame(p,bg=b,**kw)
        def label(p,s='',size=10,color=fg,bold=False,**kw): return tk.Label(p,text=s,bg=p.cget('bg'),fg=color,font=('Segoe UI',size,'bold' if bold else 'normal'),anchor='w',**kw)
        def button(p,s,cmd,primary=False):
            b=amber if primary else '#2b3038'; f='#18191c' if primary else fg
            return tk.Button(p,text=s,command=cmd,bg=b,fg=f,activebackground='#f3c58c' if primary else '#3b414b',activeforeground=f,disabledforeground=muted,relief='flat',bd=0,highlightthickness=0,padx=10,pady=8,cursor='hand2',font=('Segoe UI',10,'bold' if primary else 'normal'))
        def box(p,expand=False):
            outer=frame(p,card,highlightbackground=edge,highlightthickness=1); outer.pack(fill='both' if expand else 'x',expand=expand,pady=(0,9)); inner=frame(outer,card); inner.pack(fill='both',expand=True,padx=14,pady=11); return inner
        def note(p,s,color=muted):
            w=label(p,s,9,color,justify='left',wraplength=560); w.pack(anchor='w',fill='x',pady=(2,6)); p.bind('<Configure>',lambda e,w=w:w.configure(wraplength=max(100,e.width-8)),add='+'); return w
        def row(p): r=frame(p,p.cget('bg')); r.pack(fill='x',pady=(4,0)); return r
        def actions(p,items):
            r=row(p)
            for s,cmd,primary in items: button(r,s,cmd,primary).pack(side='left',padx=(0,6))
            return r
        self.status=tk.StringVar(value='Pair your phone, then enable remote.'); self.live=tk.StringVar(); self.url=tk.StringVar(); self.update_link()
        header=frame(root); header.pack(fill='x',padx=18,pady=(12,9)); brand=frame(header); brand.pack(side='left'); label(brand,'Grade',22,bold=True).pack(side='left'); label(brand,'Link',22,amber,True).pack(side='left'); label(brand,'  /  DESKTOP',9,muted).pack(side='left'); self.toggle=button(header,'Enable remote',self.pause,True); self.toggle.pack(side='right'); self.state_badge=label(header,'PAUSED',10,amber,True); self.state_badge.pack(side='right',padx=12)
        footer=frame(root,side); footer.pack(side='bottom',fill='x'); label(footer,size=9,color=muted,textvariable=self.status,wraplength=850,justify='left').pack(anchor='w',padx=15,pady=5); label(footer,size=9,color=muted,textvariable=self.live).pack(anchor='w',padx=15,pady=(0,5))
        body=frame(root); body.pack(fill='both',expand=True,padx=15,pady=(0,8)); sidebar=frame(body,side,width=190,highlightbackground=edge,highlightthickness=1); sidebar.pack(side='left',fill='y'); sidebar.pack_propagate(False); main=frame(body); main.pack(side='left',fill='both',expand=True,padx=(14,0))
        label(sidebar,'CONTROL CENTER',9,muted,True).pack(anchor='w',padx=12,pady=(16,9)); nav={}; pages={}
        def show(name):
            if self.pending: return
            for n,p in pages.items(): p.pack_forget(); nav[n].configure(bg='#3b3025' if n==name else side,fg=amber if n==name else muted)
            pages[name].pack(fill='both',expand=True)
        for name in ['Connection','Calibration','Workspaces & preview','Keyboard shortcuts','Tools & backup']:
            pages[name]=frame(main); b=button(sidebar,name,lambda n=name:show(n)); b.configure(anchor='w',bg=side,fg=muted); b.pack(fill='x',padx=6,pady=2); nav[name]=b
        self.summary=label(sidebar,'',12,green,True,justify='left'); self.summary.pack(side='bottom',anchor='w',padx=12,pady=14)
        def heading(p,title,desc): label(p,title,20,bold=True).pack(anchor='w'); note(p,desc)
        p=pages['Connection']; heading(p,'Connect your phone','Pair your phone and enable remote when ready.'); c=box(p); label(c,'USB connection' if self.usb_mode else 'Wi-Fi connection',14,bold=True).pack(anchor='w')
        if self.usb_mode:
            note(c,'Connect your Android phone with a data cable and enable USB debugging.'); r=row(c); self.usb_button=button(r,'Connect USB / open on phone',self.connect_usb,True); self.usb_button.pack(side='left'); button(r,'Locate adb.exe',self.choose_adb).pack(side='left',padx=6); note(c,'For cable-free pairing, reopen the launcher and choose Wi-Fi.')
        else:
            note(c,'Connect to the same trusted private network. No USB debugging required.'); note(c,f'Connection test: http://{self.ip}:{self.server.server_port}/health'); note(c,'Wi-Fi address can change with your router. Reserve this PC address in your router for a fixed link. If unreachable, run Allow_WiFi.bat on a trusted Private network.')
        c=box(p); label(c,'Private pairing link',14,bold=True).pack(anchor='w'); note(c,'Saved pairing link. Bookmark it on your phone. Keep the full link private; New pairing revokes it.'); label(c,f'http://{self.ip}:{self.server.server_port}/#••••••••••••',10,muted).pack(anchor='w',pady=5); actions(c,[('Copy link',self.copy,True),('Show QR',self.qr,False),('New pairing',self.rotate,False)]); c=box(p); label(c,'Getting started',12,bold=True).pack(anchor='w'); note(c,'1. Pair phone    2. Enable remote    3. Focus Resolve'); note(c,'Editing shortcuts need no calibration.',green)
        p=pages['Calibration']; heading(p,'Calibration','Save positions once for your Resolve window layout.'); c=box(p); r=row(c); label(r,'Profile',10,muted).pack(side='left',padx=(0,8)); self.profiles=ttk.Combobox(r,values=list(ctrl.profiles),state='readonly',width=14); self.profiles.set(ctrl.profile); self.profiles.pack(side='left'); self.profiles.bind('<<ComboboxSelected>>',self.switch); button(r,'New profile',self.new_profile).pack(side='left',padx=6); c=box(p,True); r=row(c); label(r,'Color controls',13,bold=True).pack(side='left'); self.category=ttk.Combobox(r,values=['All controls','Color wheels','Master dials','Primaries','Reset actions'],state='readonly',width=14); self.category.current(0); self.category.pack(side='right'); self.category.bind('<<ComboboxSelected>>',lambda e:self.refresh()); lf=frame(c,card); lf.pack(fill='both',expand=True,pady=6); scroll=ttk.Scrollbar(lf); scroll.pack(side='right',fill='y'); self.list=tk.Listbox(lf,bg='#171a1e',fg=fg,selectbackground='#443727',selectforeground=amber,relief='flat',highlightthickness=0,font=('Segoe UI',11),activestyle='none',yscrollcommand=scroll.set,exportselection=False,height=4); self.list.pack(side='left',fill='both',expand=True); scroll.config(command=self.list.yview); self.refresh(); self.list.selection_set(0); self.list.bind('<Double-Button-1>',lambda e:self.calibrate()); actions(c,[('Map selected (F8)',self.calibrate,True),('Batch map',self.batch_start,False),('Remove mapping',self.remove,False)]); note(p,'Map wheel center, master strip or primary NUMBER. Reset: wheel arrow or primary NAME. Hover in Resolve and press F8; Esc cancels.')
        p=pages['Workspaces & preview']; heading(p,'Workspaces & preview','Follow Resolve pages and save a separate viewer for each workspace.'); c=box(p); label(c,'01  Workspace detection',14,bold=True).pack(anchor='w'); note(c,'Map the bottom navigation bar, then teach GradeLink each workspace.'); r=row(c); self.workspace_choice=ttk.Combobox(r,values=[v.title() for v in PAGES],state='readonly',width=12); self.workspace_choice.set('Color'); self.workspace_choice.pack(side='left'); actions(c,[('Map workspace bar',self.map_bar,False),('Learn selected page',self.learn_page,True)]); note(c,'F8 confirms a position or learns the selected page.'); c=box(p); label(c,'02  Mobile video preview',14,bold=True).pack(anchor='w'); note(c,'Map the selected workspace viewer. Streaming starts only when requested.'); actions(c,[('Set / enable preview',self.map_preview,True),('Enable saved previews',self.enable_previews,False),('Disable preview',self.disable_preview,False)]); note(c,'Preview captures visible screen pixels; keep private overlays outside the viewer area.')
        p=pages['Keyboard shortcuts']; heading(p,'Keyboard shortcuts','Match GradeLink actions to your Resolve keyboard preset.'); c=box(p); label(c,'Customize actions',14,bold=True).pack(anchor='w'); names=[r[1]+'  ['+r[0]+']' for r in SHORTCUTS]; index={n:r[0] for n,r in zip(names,SHORTCUTS)}; choice=ttk.Combobox(c,values=names,state='readonly'); choice.pack(fill='x',pady=8); choice.current(0); val=tk.StringVar(value=ctrl.key_labels[SHORTCUTS[0][0]]); ttk.Entry(c,textvariable=val).pack(fill='x',ipady=6); choice.bind('<<ComboboxSelected>>',lambda e:val.set(ctrl.key_labels[index[choice.get()]]))
        def save_shortcut():
            if self.pending: return
            self.disable()
            try:
                k=index[choice.get()]; value=val.get().strip(); keys=parse_combo(value) if value else None
                with ctrl.lock:
                    labels=dict(ctrl.key_labels); labels[k]=value; tmp=DATA_DIR/'shortcuts.tmp'; tmp.write_text(json.dumps(labels,indent=2),encoding='utf-8'); tmp.replace(DATA_DIR/'shortcuts.json'); ctrl.key_labels=labels; ctrl.keys.pop(k,None); ctrl.keys.update({k:keys} if keys else {})
                self.status.set('Shortcut saved. Enable remote when ready.')
            except (ValueError,OSError) as e: self.status.set(str(e))
        def default(): val.set(next(r[2] for r in SHORTCUTS if r[0]==index[choice.get()])); save_shortcut()
        actions(c,[('Save shortcut',save_shortcut,True),('Restore default',default,False)]); note(c,'Examples: Ctrl+B, Ctrl+Backslash, Shift+F4, Left. Check Ctrl+Alt+K in Resolve. Leave a new node shortcut blank until assigned.')
        p=pages['Tools & backup']; heading(p,'Tools & backup','Keep your mappings safe and make GradeLink easy to launch.')
        c=box(p); label(c,'Calibration profile',14,bold=True).pack(anchor='w'); note(c,'Export the selected profile to JSON. Import a profile as a separate copy; existing mappings stay unchanged.'); actions(c,[('Export profile',self.export_profile,True),('Import profile',self.import_profile,False)])
        c=box(p); label(c,'Windows shortcuts',14,bold=True).pack(anchor='w'); note(c,'Create a desktop shortcut to GradeLink or optionally open the connection chooser at Windows sign-in.'); actions(c,[('Desktop shortcut',lambda:self.launch_shortcut(False),True),('Enable startup',lambda:self.launch_shortcut(True),False),('Disable startup',self.remove_startup,False)])
        c=box(p); label(c,'Connection help',14,bold=True).pack(anchor='w'); note(c,'The phone shows connection latency in Settings. If Wi-Fi fails, check the health address on the Connection page, use the same private network, and run Allow_WiFi.bat only if needed. USB: reconnect using the Connection page.'); actions(c,[('Copy health address',self.copy_health,False)])
        show('Connection')
        if ctrl.key_error: self.status.set('Shortcut file invalid; defaults loaded: '+ctrl.key_error)
        elif ctrl.config_error: self.status.set(ctrl.config_error)
        root.protocol('WM_DELETE_WINDOW',self.close); self.tick()
    def export_profile(self):
        if self.pending: return
        path=filedialog.asksaveasfilename(parent=self.root,title='Export calibration profile',defaultextension='.json',filetypes=[('GradeLink profile','*.json')],initialfile='GradeLink-profile.json')
        if not path: return
        try:
            with self.ctrl.lock:
                data={'format':'GradeLink-profile-1','name':self.ctrl.profile,**validated_profile(self.ctrl.profiles[self.ctrl.profile])}
                Path(path).write_text(json.dumps(data,indent=2),encoding='utf-8')
            self.status.set('Calibration profile exported. No pairing token included.')
        except (OSError,ValueError) as e: self.status.set(str(e))
    def import_profile(self):
        if self.pending: return
        path=filedialog.askopenfilename(parent=self.root,title='Import calibration profile',filetypes=[('GradeLink profile','*.json')])
        if not path: return
        try:
            file=Path(path)
            if file.stat().st_size>65536: raise ValueError('Profile file is too large.')
            data=json.loads(file.read_text(encoding='utf-8'))
            if not isinstance(data,dict) or data.get('format')!='GradeLink-profile-1': raise ValueError('Not a GradeLink profile.')
            profile=validated_profile(data)
            name=str(data.get('name','Imported'))[:40].strip() or 'Imported'
            base=name; i=2
            while name in self.ctrl.profiles:
                name=f'{base} ({i})'; i+=1
            self.disable()
            with self.ctrl.lock:
                old=self.ctrl.profile
                self.ctrl.profiles[name]=profile; self.ctrl.profile=name
                try: self.ctrl.save()
                except OSError:
                    self.ctrl.profile=old; self.ctrl.profiles.pop(name); raise
            self.profiles.config(values=list(self.ctrl.profiles)); self.profiles.set(name); self.refresh()
            self.status.set('Imported '+name+'. Use only with the same Resolve layout.')
        except (OSError,ValueError,TypeError) as e: self.status.set(str(e))
    def launch_shortcut(self,startup):
        if os.name!='nt': self.status.set('Windows only.'); return
        try:
            import sys
            if FROZEN:
                target=Path(sys.executable); arguments=''
            else:
                launcher=APP_DIR/'GradeLink App.pyw'
                if not launcher.is_file(): raise ValueError('Place GradeLink App.pyw beside gradelink.py.')
                target=Path(sys.executable).with_name('pythonw.exe')
                if not target.is_file(): target=Path(sys.executable)
                arguments='"'+str(launcher)+'"'
            env=dict(os.environ,GL_TARGET=str(target),GL_ARGS=arguments,GL_DIR=str(APP_DIR),GL_SPECIAL='Startup' if startup else 'Desktop')
            script="$ErrorActionPreference='Stop'; $w=New-Object -ComObject WScript.Shell; $p=Join-Path ($w.SpecialFolders.Item($env:GL_SPECIAL)) 'GradeLink.lnk'; $s=$w.CreateShortcut($p); $s.TargetPath=$env:GL_TARGET; $s.Arguments=$env:GL_ARGS; $s.WorkingDirectory=$env:GL_DIR; $s.Description='GradeLink companion'; $s.Save()"
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=env,check=True,capture_output=True,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.status.set('Startup enabled: the connection chooser opens when you sign in.' if startup else 'GradeLink desktop shortcut created.')
        except (OSError,ValueError,subprocess.SubprocessError) as e: self.status.set('Could not create shortcut: '+str(e))
    def remove_startup(self):
        if os.name!='nt': self.status.set('Windows only.'); return
        try:
            script="$ErrorActionPreference='Stop'; $w=New-Object -ComObject WScript.Shell; $p=Join-Path ($w.SpecialFolders.Item('Startup')) 'GradeLink.lnk'; if(Test-Path -LiteralPath $p){Remove-Item -LiteralPath $p}"
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],check=True,capture_output=True,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.status.set('GradeLink startup disabled.')
        except (OSError,subprocess.SubprocessError) as e: self.status.set('Could not remove startup: '+str(e))
    def copy_health(self):
        self.root.clipboard_clear(); self.root.clipboard_append(f'http://{self.ip}:{self.server.server_port}/health'); self.status.set('Copied connection test address.')
    def disable_preview(self):
        self.server.preview.stop(); self.status.set('Preview disabled on PC.')
    def enable_previews(self):
        self.server.preview.enable(); self.status.set('Saved previews enabled. Focus a learned workspace with a mapped viewer.')
    def map_bar(self): self.map_area('bar')
    def map_preview(self): self.map_area('viewer')
    def learn_page(self): self.map_area('learn')
    def map_area(self,kind):
        if self.pending: return
        try: from PIL import ImageGrab
        except ImportError:
            msg='Preview support is missing. Reinstall the full GradeLink build.' if FROZEN else 'Close GradeLink and run Enable_Preview.bat once. Then restart GradeLink.'
            messagebox.showinfo('Install capture support',msg,parent=self.root); return
        page=self.workspace_choice.get().lower(); ws=self.server.workspace
        if kind!='bar' and not ws.box:
            messagebox.showinfo('First step','Map workspace bar first: select the entire bottom row of Resolve page buttons.',parent=self.root); return
        if kind=='viewer' and page not in ws.refs:
            messagebox.showinfo('Learn page first','Choose the workspace, click Learn selected page, then map its viewer.',parent=self.root); return
        instructions={'bar':'Select the TOP-LEFT and BOTTOM-RIGHT corners of the entire bottom Resolve workspace navigation row (Media through Deliver). Press F8 at each corner. Avoid the Windows taskbar. Remapping clears learned page samples, not viewer rectangles.', 'learn':'Open the '+page.title()+' page in Resolve. Move the pointer away from the navigation bar and press F8 once. Make sure the bottom workspace bar is visible.', 'viewer':'Open the '+page.title()+' workspace in Resolve. Press F8 at the TOP-LEFT then BOTTOM-RIGHT of its video viewer. Preview shares visible screen pixels, including overlapping content. Avoid private overlays.'}
        if not messagebox.askokcancel('Workspace setup',instructions[kind]+'\n\nEsc cancels. Use USB or trusted Wi-Fi.',parent=self.root): return
        self.disable_preview(); self.disable(); self.pending=True; self.root.iconify()
        win=self.ctrl.win; state={'held':win.held(0x77),'first':None}; deadline=time.monotonic()+120
        def finish(msg):
            self.pending=False; self.root.deiconify(); self.root.lift(); self.status.set(msg)
        def poll():
            if not self.pending: return
            if win.held(0x1B) or time.monotonic()>deadline: finish('Mapping cancelled.'); return
            pressed=win.held(0x77)
            if pressed and not state['held']:
                layout=win.layout(); x,y=win.pos(); hwnd=win.u.GetForegroundWindow()
                if not layout or not(layout[0]<=x<layout[2] and layout[1]<=y<layout[3]): finish('Focus Resolve and hover inside its window. Try again.'); return
                try:
                    if kind=='learn':
                        ws.learn(page,layout); finish('Learned '+page.title()+'. Repeat for other workspaces.'); return
                    if state['first'] is None: state['first']=(x,y,layout,hwnd)
                    else:
                        x0,y0,old,h=state['first']
                        if old!=layout or h!=hwnd or x-x0<64 or y-y0<(12 if kind=='bar' else 36): raise ValueError('Invalid rectangle. Select top-left then bottom-right in the same window.')
                        if kind=='bar': ws.set_bar((x0,y0,x,y),layout); finish('Workspace bar mapped. Choose a page and click Learn selected page.'); return
                        from workspace import recognize, signature
                        with ws.lock: actual=recognize(signature(ws.box),ws.refs) if tuple(layout)==ws.layout else None
                        if actual!=page: raise ValueError('Selected workspace not recognized. Learn it again with the mouse outside the bar.')
                        self.server.preview.configure(page,(x0,y0,x,y),layout,hwnd); finish('Saved '+page.title()+' viewer. Enable remote for controls.'); return
                except Exception as e: finish(str(e)); return
            state['held']=pressed; self.root.after(50,poll)
        self.root.after(100,poll)
    def choose_adb(self):
        path=filedialog.askopenfilename(title='Select adb.exe from Android platform-tools',filetypes=[('ADB executable','adb.exe'),('Executables','*.exe')])
        if path: self.adb=path; self.status.set('ADB selected. Click Connect USB.')
    def connect_usb(self):
        if self.usb_busy or self.pending: return
        if not self.adb: self.adb=usb.find_adb()
        if not self.adb:
            self.status.set('ADB not found. Click Locate adb.exe, or put official platform-tools beside GradeLink.'); return
        self.disable(); self.usb_busy=True; self.usb_button.config(state='disabled'); self.status.set('Connecting USB… unlock your phone and accept debugging.')
        adb,url=self.adb,self.url.get()
        def worker():
            try: result=usb.connect(adb,url)
            except Exception as e: result='USB connection failed: '+str(e)
            self.usb_results.put(result)
        threading.Thread(target=worker,daemon=True).start()
    def update_link(self): self.url.set(f'http://{self.ip}:{self.server.server_port}/#{self.server.token}')
    def copy(self): self.root.clipboard_clear(); self.root.clipboard_append(self.url.get()); self.status.set('Copied private pairing link.')
    def qr(self):
        if self.usb_mode: messagebox.showinfo('USB pairing','Use Connect USB to open the full link on the connected phone.'); return
        try: import qrcode
        except ImportError: messagebox.showinfo('QR pairing','QR support is unavailable. Use Copy link, or install optional QR support in source mode.'); return
        qr=qrcode.QRCode(border=4); qr.add_data(self.url.get()); qr.make(fit=True); matrix=qr.get_matrix(); scale=6
        w=tk.Toplevel(self.root); w.title('Scan with phone camera'); n=len(matrix)*scale
        c=tk.Canvas(w,width=n,height=n,bg='white',highlightthickness=0); c.pack(padx=10,pady=10)
        for y,row in enumerate(matrix):
            for x,v in enumerate(row):
                if v: c.create_rectangle(x*scale,y*scale,(x+1)*scale,(y+1)*scale,fill='black',width=0)
        ttk.Label(w,text='Trusted Wi-Fi only. Keep this QR private.').pack(pady=8)
    def disable(self):
        with self.ctrl.lock: self.ctrl.enabled=False; self.ctrl.release()
    def rotate(self):
        if self.usb_busy: return
        mode='USB' if self.usb_mode else 'Wi-Fi'
        if not messagebox.askyesno('New pairing',f'Revoke the saved {mode} link? You will need to pair again and update your bookmark.',parent=self.root):
            return
        self.disable()
        self.server.preview.stop()
        try:
            with self.ctrl.lock:
                self.server.token=rotate_token(self.server.pairing_path)
        except OSError:
            self.status.set('Could not save new pairing. Previous link retained; remote paused.')
            messagebox.showerror('New pairing','Could not save the new pairing key in your user profile. The previous link has not changed.',parent=self.root)
            return
        self.update_link(); self.status.set('New pairing saved. Update your phone bookmark and enable remote again.')
    def tick(self):
        try:
            result=self.usb_results.get_nowait()
            self.usb_busy=False; self.usb_button.config(state='normal'); self.status.set(result)
        except queue.Empty: pass
        with self.ctrl.lock: d=self.ctrl.status()
        label='Pause remote' if d['enabled'] else 'Enable remote'
        self.state_badge.config(text='ENABLED' if d['enabled'] else 'PAUSED',fg='#81c9a1' if d['enabled'] else '#e9b36e')
        summary=f"{len(d['mapped'])} / 19 mapped\n{len(d['resets'])} / 15 resets"
        if self.summary.cget('text')!=summary: self.summary.config(text=summary)
        if self.toggle.cget('text')!=label: self.toggle.config(text=label)
        live=(('Enabled' if d['enabled'] else 'Paused')+' • '+str(len(d['mapped']))+'/19 controls · '+str(len(d['resets']))+'/15 resets mapped • '+('Resolve focused' if d['focused'] else 'Resolve not focused'))
        if self.live.get()!=live: self.live.set(live)
        self.root.after(600,self.tick)
    def pause(self):
        if self.pending: return
        with self.ctrl.lock:
            self.ctrl.enabled=not self.ctrl.enabled; self.ctrl.release()
    def refresh(self):
        selected=self.selected() if hasattr(self,'visible_keys') else None
        category=self.category.get()
        self.visible_keys=[k for k in CONTROLS if category=='All controls' or (category=='Color wheels' and k in WHEELS) or (category=='Master dials' and k.endswith('_level')) or (category=='Primaries' and k in ADJUSTMENTS) or (category=='Reset actions' and k.startswith('reset_'))]
        self.list.delete(0,'end')
        for k in self.visible_keys: self.list.insert('end',('✓  ' if k in self.ctrl.points else '○  ')+CONTROLS[k])
        if self.visible_keys: self.list.selection_set(self.visible_keys.index(selected) if selected in self.visible_keys else 0)
    def selected(self):
        s=self.list.curselection(); return self.visible_keys[s[0]] if s and s[0]<len(self.visible_keys) else None
    def switch(self,event=None):
        if self.pending: return
        self.disable(); self.ctrl.profile=self.profiles.get(); self.ctrl.save(); self.refresh()
    def new_profile(self):
        if self.pending: return
        from tkinter.simpledialog import askstring
        name=askstring('New profile','Name for this Resolve layout:',parent=self.root)
        if not name or not name.strip(): return
        name=name.strip()[:40]
        if name in self.ctrl.profiles: messagebox.showinfo('Profile','Name already exists.'); return
        self.disable(); self.ctrl.profiles[name]={'points':{},'layout':None}; self.ctrl.profile=name; self.ctrl.save(); self.profiles.config(values=list(self.ctrl.profiles)); self.profiles.set(name); self.refresh()
    def capture(self,k):
        with self.ctrl.lock:
            layout=self.ctrl.win.layout()
            if not layout: return 'Focus Resolve first.'
            pos=self.ctrl.win.pos()
            if not (layout[0]<=pos[0]<layout[2] and layout[1]<=pos[1]<layout[3]): return 'Cursor must be inside Resolve.'
            if self.ctrl.layout and self.ctrl.layout!=layout and self.ctrl.points: return 'Window layout changed. Use a new profile or remove old mappings.'
            self.ctrl.profiles[self.ctrl.profile]['layout']=layout; self.ctrl.points[k]=list(pos); self.ctrl.save(); return None
    def edit_shortcuts(self):
        if self.pending: return
        self.disable()
        w=tk.Toplevel(self.root); w.title('Customize GradeLink shortcuts'); w.geometry('520x420'); w.transient(self.root)
        ttk.Label(w,text='Match your Resolve keyboard preset. Changes affect this PC only.',wraplength=490).pack(padx=10,pady=8)
        names=[r[1]+'  ['+r[0]+']' for r in SHORTCUTS]; index={n:r[0] for n,r in zip(names,SHORTCUTS)}
        choice=ttk.Combobox(w,values=names,state='readonly'); choice.pack(fill='x',padx=10); choice.current(0)
        val=tk.StringVar(value=self.ctrl.key_labels[SHORTCUTS[0][0]]); ttk.Entry(w,textvariable=val).pack(fill='x',padx=10,pady=8)
        msg=tk.StringVar(value='Examples: Ctrl+B, Ctrl+Backslash, Shift+F4, Left'); ttk.Label(w,textvariable=msg,wraplength=480).pack(padx=10)
        choice.bind('<<ComboboxSelected>>',lambda e:val.set(self.ctrl.key_labels[index[choice.get()]]))
        def save():
            try:
                k=index[choice.get()]; value=val.get().strip(); combo=parse_combo(value) if value else None
                with self.ctrl.lock:
                    labels=dict(self.ctrl.key_labels); labels[k]=value
                    tmp=DATA_DIR/'shortcuts.tmp'; tmp.write_text(json.dumps(labels,indent=2),encoding='utf-8'); tmp.replace(DATA_DIR/'shortcuts.json')
                    self.ctrl.key_labels=labels; self.ctrl.keys.pop(k,None); self.ctrl.keys.update({k:combo} if combo else {})
                msg.set('Saved. Phone updates automatically.')
            except (ValueError,OSError) as e: msg.set(str(e))
        ttk.Button(w,text='Save shortcut',command=save).pack(pady=10)
        def default():
            val.set(next(r[2] for r in SHORTCUTS if r[0]==index[choice.get()])); save()
        ttk.Button(w,text='Restore selected default',command=default).pack()
        ttk.Label(w,text='Open Keyboard Customization in Resolve to verify a shortcut. The app does not change Resolve settings.',wraplength=480).pack(padx=10,pady=12)
    def calibrate(self):
        k=self.selected()
        if self.pending: return
        if not k: self.status.set('Select a control in the list first.'); return
        self.pending=True; self.disable(); self.status.set('Mapping '+CONTROLS[k]+' — switch to Resolve, hover, then press F8. Esc cancels.')
        self.root.iconify(); state={'held':self.ctrl.win.held(0x77)}; deadline=time.monotonic()+120
        def finish(msg):
            self.pending=False; self.refresh(); self.list.selection_clear(0,'end'); self.list.selection_set(self.visible_keys.index(k)) if k in self.visible_keys else None; self.root.deiconify(); self.root.lift(); self.status.set(msg)
        def poll():
            if not self.pending: return
            if self.ctrl.win.held(0x1B) or time.monotonic()>deadline: finish('Mapping cancelled.'); return
            pressed=self.ctrl.win.held(0x77)
            if pressed and not state['held']:
                err=self.capture(k)
                if not err: finish('Saved '+CONTROLS[k]+'. Enable remote when ready.'); return
                finish(err+' Select Map selected and try again.'); return
            state['held']=pressed; self.root.after(50,poll)
        self.root.after(100,poll)
    def batch_start(self):
        if self.pending: return
        remaining=[k for k in CONTROLS if not k.startswith('reset_') and k not in self.ctrl.points]
        if not remaining: self.status.set('All 19 adjustment controls mapped. Map reset rows individually.'); return
        self.pending=True; self.disable(); self.root.iconify(); w=tk.Toplevel(self.root); w.title('Batch calibration'); w.geometry('360x96+12+12'); w.attributes('-topmost',True)
        text=tk.StringVar(); ttk.Label(w,textvariable=text,wraplength=340).pack(padx=8,pady=8)
        state={'held':True}
        def end():
            self.pending=False; w.destroy(); self.root.deiconify(); self.refresh(); self.status.set('Batch mapping ended. Enable remote when ready.')
        w.protocol('WM_DELETE_WINDOW',end)
        def poll():
            if not self.pending: return
            if self.ctrl.win.held(0x1B) or not remaining: end(); return
            pressed=self.ctrl.win.held(0x77)
            if pressed and not state['held']:
                err=self.capture(remaining[0])
                if err: text.set(err+'\nTry F8 again.')
                else:
                    remaining.pop(0)
                    if not remaining: end(); return
                    text.set('Hover: '+CONTROLS[remaining[0]]+'\nF8 to save • Esc to finish')
            state['held']=pressed; self.root.after(60,poll)
        text.set('Focus Resolve; hover: '+CONTROLS[remaining[0]]+'\nF8 to save • Esc to finish'); self.root.after(150,poll)
    def remove(self):
        k=self.selected()
        if k and not self.pending:
            self.disable(); self.ctrl.points.pop(k,None)
            if not self.ctrl.points: self.ctrl.profiles[self.ctrl.profile]['layout']=None
            self.ctrl.save(); self.refresh()
    def close(self): self.server.preview.stop(); self.disable(); self.pending=False; self.root.destroy()

def main():
    if os.name!='nt': raise SystemExit('The companion requires Windows.')
    parser=argparse.ArgumentParser(); parser.add_argument('--wifi',action='store_true'); args=parser.parse_args()
    ensure_data_dir(); setup_windows_dpi(); win=Win(); ctrl=Controller(win); ip='127.0.0.1'; network=ipaddress.IPv4Network('127.0.0.0/8'); root=tk.Tk(); root.withdraw()
    if args.wifi:
        from tkinter.simpledialog import askstring
        candidates=wifi_candidates()
        private=[r for r in candidates if r[2]=='Private']
        if not private:
            messagebox.showerror('GradeLink Wi-Fi','No eligible private LAN adapter found. On your trusted home network, set the Windows network profile to Private, then reopen GradeLink. USB mode works without LAN access.',parent=root)
            root.destroy(); return
        options='\n'.join(f'{ip_addr}  —  {name} ({profile})' for ip_addr,name,profile,_,_prefix in private)
        default=private[0][0]
        choice=askstring('Wi-Fi connection','Choose the PC address for the same network as your phone. No USB needed.\n\n'+(options or 'Use ipconfig to find your Wi-Fi/Ethernet IPv4 address.')+'\n\nEnter the IPv4 address (avoid VPN/virtual adapters):',initialvalue=default,parent=root)
        if not choice: root.destroy(); return
        try:
            address=ipaddress.IPv4Address(choice.strip())
            selected=next((r for r in private if r[0]==str(address)),None)
            if selected is None or not lan_address(address): raise ValueError()
            ip=str(address); network=ipaddress.IPv4Network(f'{ip}/{selected[4]}',strict=False)
        except ValueError: messagebox.showerror('GradeLink','Choose one of the listed Private-network IPv4 addresses.'); root.destroy(); return
    try: server=Server((ip,8767),Handler,network)
    except OSError as e: messagebox.showerror('GradeLink',str(e)); root.destroy(); return
    server.pairing_path=token_path('wifi' if args.wifi else 'usb')
    try:
        server.token=load_or_create_token(server.pairing_path)
    except OSError:
        server.server_close()
        messagebox.showerror('GradeLink','Could not read or save the pairing key in your user profile. Check folder permissions and free disk space, then reopen GradeLink.',parent=root)
        root.destroy(); return
    server.ctrl=ctrl; server.workspace=Workspace(win,DATA_DIR/'workspace.json'); server.preview=Preview(win,server.workspace)
    threading.Thread(target=server.serve_forever,daemon=True).start(); threading.Thread(target=ctrl.watchdog,daemon=True).start()
    threading.Thread(target=server.workspace.watch,daemon=True).start()
    try:
        Desktop(root,ctrl,server,ip); root.deiconify(); root.mainloop()
    finally:
        with ctrl.lock: ctrl.enabled=False; ctrl.release(False)
        server.preview.stop(); server.shutdown(); server.server_close()
if __name__=='__main__': main()
