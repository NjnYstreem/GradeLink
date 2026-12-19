"""Optional real Chromium UI smoke test using a mocked Windows backend."""
import sys
from pathlib import Path
import tempfile
import threading
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from playwright.sync_api import sync_playwright
import gradelink as gl
from workspace import Workspace
from test_core import DummyWin,MockPreview

def main():
    with tempfile.TemporaryDirectory() as tmp, patch.object(gl,'DATA_DIR',Path(tmp)), patch.object(gl,'CONFIG',Path(tmp)/'calibration.json'):
        win=DummyWin()
        server=gl.Server(('127.0.0.1',0),gl.Handler)
        server.ctrl=gl.Controller(win);server.ctrl.enabled=True
        server.workspace=Workspace(win,Path(tmp)/'workspace.json')
        server.preview=MockPreview()
        server.token='local-test-only'
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True)
                page=browser.new_page(viewport={'width':760,'height':360},device_scale_factor=1,is_mobile=True,has_touch=True)
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(f'http://127.0.0.1:{server.server_port}/#{server.token}')
                page.wait_for_function("document.body.classList.contains('layout-landscape') && !document.querySelector('[data-key=play]').disabled")
                page.locator('[data-tab=wheels]').click()
                page.wait_for_function("!document.getElementById('page-wheels').hidden")
                page.wait_for_timeout(150)
                assert page.locator('#landscapeWorkspace').is_visible()
                assert page.locator('#wheels .wheel').count()==4
                assert page.evaluate("""() => [...document.querySelectorAll('#wheels .dial')].every(el => el.getBoundingClientRect().bottom <= visualViewport.height + 2)""")
                page.set_viewport_size({'width':650,'height':300})
                page.locator('[data-tab=edit]').click();page.wait_for_timeout(150)
                pager=page.locator('#page-edit .fit-pager')
                assert pager.is_visible()
                first=page.locator('#editKeys .keytile').first
                assert first.is_visible()
                pager.get_by_role('button',name='Next ▶').click()
                assert not first.is_visible()
                page.set_viewport_size({'width':390,'height':844})
                page.wait_for_function("document.body.classList.contains('layout-portrait')")
                page.wait_for_function("[...document.querySelectorAll('#editKeys .keytile')].every(e=>!e.hidden)")
                page.locator('[data-tab=deck]').click();page.locator('#deckEdit').click()
                page.locator('#deckName').fill('Test deck');page.locator('#deckNew').click()
                page.locator('#deckAddChoice').select_option('marker');page.locator('#deckAdd').click()
                assert page.locator('#deckGrid [data-key=marker]').count()==1
                page.reload()
                page.wait_for_function("!document.querySelector('[data-key=play]').disabled")
                page.locator('[data-tab=deck]').click()
                assert page.locator('#deckGrid [data-key=marker]').count()==1
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown();server.server_close();t.join(2)
    print('Browser smoke test passed (mock backend).')

if __name__=='__main__':main()
