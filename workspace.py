"""Local-only workspace recognition using user-calibrated navigation bar samples."""
import base64, json, threading, time
from pathlib import Path
PAGES=('media','cut','edit','fusion','color','fairlight','deliver')
SIZE=(160,20)

def rectangle(v):
    return isinstance(v,(list,tuple)) and len(v)==4 and all(type(n)==int and abs(n)<=100000 for n in v) and v[2]>v[0] and v[3]>v[1]

def inside(box,layout):
    return rectangle(box) and rectangle(layout) and layout[0]<=box[0]<box[2]<=layout[2] and layout[1]<=box[1]<box[3]<=layout[3]

def signature(box, capture=None):
    from PIL import ImageGrab, Image
    if capture is not None:
        shot=capture.grab(tuple(box))
        image=Image.frombytes('RGB',shot.size,bytes(shot.bgra),'raw','BGRX')
    else:
        image=ImageGrab.grab(bbox=tuple(box),all_screens=True,include_layered_windows=False).convert('RGB')
    return image.resize(SIZE,Image.Resampling.BOX).tobytes()

def distance(a,b):
    return sum(abs(x-y) for x,y in zip(a,b))/len(a)

def recognize(sample,refs):
    ranks=sorted((distance(sample,ref),page) for page,ref in refs.items() if len(ref)==len(sample))
    if not ranks: return None
    best,page=ranks[0]
    if len(ranks)==1: return page if best<=0.8 else None
    second=ranks[1][0]
    return page if best<=8 and second-best>=0.12 and best<=second*0.65 else None

class Workspace:
    def __init__(self,win,path):
        self.win=win; self.path=Path(path); self.lock=threading.RLock(); self.box=None; self.layout=None; self.refs={}; self.regions={}; self.page=None; self.seen=0; self.revision=0; self.client_seen=0
        try:
            d=json.loads(self.path.read_text()); box=d.get('bar'); layout=d.get('layout')
            if inside(box,layout):
                self.box=tuple(box); self.layout=tuple(layout)
                for p,v in d.get('samples',{}).items():
                    raw=base64.b64decode(v,validate=True)
                    if p in PAGES and len(raw)==SIZE[0]*SIZE[1]*3: self.refs[p]=raw
            for p,v in d.get('viewers',{}).items():
                if p in PAGES and inside(v.get('box'),v.get('layout')): self.regions[p]=(tuple(v['box']),tuple(v['layout']))
        except (OSError,ValueError,TypeError,AttributeError,KeyError): pass
    def save(self):
        with self.lock:
            d={'bar':self.box,'layout':self.layout,'samples':{p:base64.b64encode(v).decode('ascii') for p,v in self.refs.items()},'viewers':{p:{'box':v[0],'layout':v[1]} for p,v in self.regions.items()}}
            tmp=self.path.with_suffix('.tmp'); tmp.write_text(json.dumps(d)); tmp.replace(self.path)
    def set_bar(self,box,layout):
        if not inside(box,layout): raise ValueError('Workspace bar must be inside Resolve.')
        with self.lock:
            self.box=tuple(box); self.layout=tuple(layout); self.refs={}; self.page=None; self.seen=0; self.revision+=1; self.save()
    def learn(self,page,layout):
        with self.lock:
            if page not in PAGES or self.box is None or self.layout!=tuple(layout): raise ValueError('Map the workspace bar first, in this same Resolve layout.')
            self.refs[page]=signature(self.box); self.page=None; self.seen=0; self.revision+=1; self.save()
    def set_region(self,page,box,layout):
        if page not in PAGES or not inside(box,layout): raise ValueError('Select a valid viewer inside the Resolve window.')
        with self.lock: self.regions[page]=(tuple(box),tuple(layout)); self.save()
    def note_activity(self):
        with self.lock: self.client_seen=time.monotonic()
    def current(self):
        with self.lock: return self.page if time.monotonic()-self.seen<1.2 else None
    def status(self):
        with self.lock: return {'workspace':self.current(),'workspace_learned':list(self.refs),'workspace_bar':bool(self.box),'preview_pages':list(self.regions)}
    def watch(self):
        capture=None; tried_mss=False
        while True:
            try:
                with self.lock: box,layout,refs,rev,seen=self.box,self.layout,dict(self.refs),self.revision,self.client_seen
                page=None
                if box and refs and time.monotonic()-seen<6 and tuple(self.win.layout() or ())==layout:
                    if not tried_mss:
                        tried_mss=True
                        try:
                            import mss
                            capture=mss.mss()
                        except Exception: pass
                    try: sample=signature(box,capture)
                    except Exception:
                        if capture is None: raise
                        try: capture.close()
                        except Exception: pass
                        capture=None; sample=signature(box)
                    page=recognize(sample,refs)
                    if tuple(self.win.layout() or ())!=layout: page=None
                with self.lock:
                    if rev==self.revision: self.page=page; self.seen=time.monotonic()
            except Exception:
                with self.lock: self.page=None; self.seen=0
            time.sleep(.35)
