"""Check the single-page JavaScript with a locally installed Node.js."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

root=Path(__file__).resolve().parent.parent
html=(root/'panel.html').read_text(encoding='utf-8')
js=html.split('<script>',1)[1].split('</script>',1)[0]
with TemporaryDirectory() as d:
    path=Path(d)/'panel.js';path.write_text(js,encoding='utf-8')
    subprocess.run(['node','--check',str(path)],check=True)
print('Panel JavaScript syntax: OK')
