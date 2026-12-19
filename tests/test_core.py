"""Tests exercise real controller and HTTP logic without controlling any desktop."""
import ipaddress
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import gradelink as gl
from app_paths import VERSION
from pairing import load_or_create_token, rotate_token
from workspace import Workspace, SIZE, inside, recognize

class DummyWin:
    def __init__(self):
        self.focus=True; self.bounds=[0,0,1000,800]; self.cursor=(10,10)
        self.keys=[]; self.mouse_down=False; self.clicks=0; self.modifiers=set()
    def focused(self): return self.focus
    def layout(self): return self.bounds if self.focus else None
    def held(self,k): return k in self.modifiers
    def pos(self): return self.cursor
    def move(self,x,y): self.cursor=(x,y)
    def relative(self,x,y): self.cursor=(self.cursor[0]+x,self.cursor[1]+y)
    def down(self): self.mouse_down=True; self.clicks+=1
    def up(self): self.mouse_down=False
    def key(self,k): self.keys.append(k)
    def clamp(self,x,y): return max(0,min(999,x)),max(0,min(799,y))

class MockPreview:
    def __init__(self): self.stopped=False
    def stop(self): self.stopped=True
    def snapshot(self,quality): return 200,b'image'

class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)
        self.patches=[patch.object(gl,'CONFIG',self.path/'calibration.json'),patch.object(gl,'DATA_DIR',self.path)]
        for p in self.patches:p.start()
        self.win=DummyWin(); self.ctrl=gl.Controller(self.win)
        self.ctrl.profiles['Default']={'points':{'lift':[100,100],'contrast':[300,300],'reset_lift':[150,100]},'layout':[0,0,1000,800]}
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.temp.cleanup()
    def enable(self): self.ctrl.enabled=True
    def test_initially_paused_and_unmapped_shortcuts(self):
        self.assertFalse(self.ctrl.enabled)
        self.assertNotIn('node_prev',self.ctrl.keys)
        self.assertEqual(gl.parse_combo('Ctrl+Shift+Z'),(17,16,90))
        for invalid in ['Ctrl','Alt+Shift','X+Y','Ctrl+Ctrl+A','unknown']:
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):gl.parse_combo(invalid)
        with self.assertRaises(ValueError):self.ctrl.event({'op':'key','control':'play'})
    def test_focus_and_modifier_checks(self):
        self.enable(); self.win.focus=False
        with self.assertRaises(ValueError):self.ctrl.event({'op':'key','control':'play'})
        self.win.focus=True;self.win.modifiers.add(17)
        with self.assertRaises(ValueError):self.ctrl.event({'op':'key','control':'play'})
        self.assertEqual(self.win.keys,[])
    def test_jog_batch_validated(self):
        self.enable()
        for invalid in (0,7,-7,True,'3',None):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):self.ctrl.event({'op':'jog','count':invalid})
        self.ctrl.event({'op':'jog','count':3})
        self.assertEqual(self.win.keys,[self.ctrl.keys['next_frame']]*3)
        time.sleep(.06)
        self.ctrl.event({'op':'jog','count':-2})
        self.assertEqual(self.win.keys[-2:],[self.ctrl.keys['prev_frame']]*2)
    def test_drag_end_stop_and_layout_change(self):
        self.enable()
        self.ctrl.event({'op':'start','id':'test','control':'lift'})
        self.assertTrue(self.win.mouse_down)
        self.ctrl.event({'op':'move','id':'test','dx':5,'dy':2})
        self.assertEqual(self.win.cursor,(105,102))
        self.ctrl.event({'op':'end','id':'test'})
        self.assertFalse(self.win.mouse_down)
        self.assertEqual(self.win.cursor,(10,10))
        self.ctrl.event({'op':'start','id':'test2','control':'contrast'})
        self.ctrl.event({'op':'move','id':'test2','dx':5,'dy':80})
        self.assertEqual(self.win.cursor,(305,300))
        self.win.bounds=[0,0,900,700]
        with self.assertRaises(ValueError):self.ctrl.event({'op':'move','id':'test2','dx':1,'dy':0})
        self.assertFalse(self.win.mouse_down)
        self.ctrl.event({'op':'stop'})
        self.assertFalse(self.ctrl.enabled)
    def test_watchdog_releases_on_focus_loss_timeout_and_escape(self):
        self.enable();self.ctrl.event({'op':'start','id':'a','control':'lift'})
        self.win.focus=False;self.ctrl.check_watchdog()
        self.assertFalse(self.win.mouse_down);self.assertIsNone(self.ctrl.active)
        self.win.focus=True;self.ctrl.event({'op':'start','id':'b','control':'lift'})
        self.ctrl.active['last']-=2;self.ctrl.check_watchdog()
        self.assertFalse(self.win.mouse_down)
        self.ctrl.event({'op':'start','id':'c','control':'lift'})
        self.win.modifiers.add(0x1B);self.ctrl.check_watchdog()
        self.assertFalse(self.win.mouse_down)
    def test_reset_and_calibration_roundtrip(self):
        self.enable(); self.ctrl.event({'op':'reset','control':'lift'})
        self.assertEqual(self.win.clicks,1);self.assertFalse(self.win.mouse_down)
        self.ctrl.save()
        new=gl.Controller(self.win)
        self.assertEqual(new.points,self.ctrl.points)
        self.assertFalse(new.enabled)
        for bad in ({'layout':[0,0,100,100],'points':{'lift':[500,0]}},{'layout':[0,0,100,100],'points':{'wrong':[0,0]}}):
            with self.assertRaises(ValueError):gl.validated_profile(bad)
    def test_http_auth_host_origin_and_json(self):
        self.enable()
        ws=Workspace(self.win,self.path/'workspace.json')
        server=gl.Server(('127.0.0.1',0),gl.Handler)
        server.ctrl=self.ctrl;server.workspace=ws;server.preview=MockPreview();pairing_path=self.path/'usb.key';server.token=load_or_create_token(pairing_path);token=server.token
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        def req(path,token=None,body=None,headers=None):
            h={} if token is None else {'X-GradeLink-Token':token}
            if body is not None:h['Content-Type']='application/json'
            h.update(headers or {})
            r=Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=h)
            try:
                with urlopen(r,timeout=3) as res:return res.status,res.read()
            except HTTPError as e:
                return e.code,e.read()
        try:
            self.assertEqual(json.loads(req('/health')[1])['version'],VERSION)
            self.assertEqual(req('/health',headers={'Host':'example.invalid'})[0],403)
            self.assertEqual(req('/status')[0],403)
            self.assertEqual(req('/status',token)[0],200)
            self.assertGreater(ws.client_seen,0)
            self.assertEqual(req('/preview?quality=low')[0],403)
            self.assertEqual(req('/preview?quality=low',token)[0],200)
            self.assertEqual(req('/event','wrong',{'op':'key','control':'play'})[0],403)
            self.assertEqual(req('/event',token,{'op':'stop'},{'Origin':'http://example.invalid'})[0],403)
            self.assertEqual(req('/event',token,{'op':'stop'},{'Content-Type':'text/plain'})[0],400)
            self.assertEqual(req('/event',token,[])[0],400)
            self.assertEqual(req('/event',token,{'op':'jog','count':2},{'Origin':base})[0],200)
            self.assertEqual(req('/event',token,{'op':'stop'})[0],200)
            self.assertTrue(server.preview.stopped);self.assertFalse(self.ctrl.enabled)
            self.assertFalse(server.verify_request(None,('192.168.1.2',1)))
            self.assertEqual(load_or_create_token(pairing_path), token)
            server.token=rotate_token(pairing_path)
            self.assertEqual(req('/status',token)[0],403)
            self.assertEqual(req('/event',token,{'op':'stop'})[0],403)
            self.assertEqual(req('/status',load_or_create_token(pairing_path))[0],200)
        finally:
            server.shutdown();server.server_close();thread.join(2)
    def test_subnet_validation(self):
        self.assertTrue(gl.lan_address('192.168.0.4'))
        self.assertTrue(gl.lan_address('10.0.0.4'))
        self.assertFalse(gl.lan_address('8.8.8.8'))
        self.assertFalse(gl.lan_address('100.64.0.3'))
        self.assertFalse(gl.lan_address('127.0.0.1'))
    def test_workspace_region_validation_and_recognition(self):
        self.assertTrue(inside([1,1,100,100],[0,0,100,100]))
        self.assertFalse(inside([-1,1,100,100],[0,0,100,100]))
        ws=Workspace(self.win,self.path/'workspace.json')
        with self.assertRaises(ValueError):ws.set_region('color',[0,0,200,200],[0,0,100,100])
        ws.set_region('color',[0,0,80,80],[0,0,100,100])
        n=SIZE[0]*SIZE[1]*3
        a,b=bytes(n),bytes([100])*n
        self.assertEqual(recognize(a,{'edit':a,'color':b}),'edit')
        self.assertIsNone(recognize(bytes([50])*n,{'edit':a,'color':b}))

if __name__=='__main__':unittest.main()
