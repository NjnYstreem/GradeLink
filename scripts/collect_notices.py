"""Copy available package and runtime license texts into the Windows bundle."""
from importlib import metadata
from pathlib import Path
import re
import shutil
import sys

dest=Path(sys.argv[1]).resolve()
dest.mkdir(parents=True,exist_ok=True)
notes=['GradeLink third-party components', '', 'The MIT license covers GradeLink source code, not separately licensed dependencies.']
for pkg in sorted(metadata.distributions(),key=lambda d:d.metadata.get('Name','').lower()):
    name=pkg.metadata.get('Name','package')
    slug=re.sub(r'[^A-Za-z0-9_.-]','_',name)
    notes.append(f'{name} {pkg.version}')
    target=dest/slug
    for f in pkg.files or []:
        source=pkg.locate_file(f)
        if source.is_file() and (f.name.upper().startswith(('LICENSE','LICENCE','COPYING','NOTICE')) or 'licenses' in f.parts):
            target.mkdir(exist_ok=True)
            filename='_'.join(f.parts[-3:]).replace(':','_')
            shutil.copyfile(source,target/filename)
base=Path(sys.base_prefix)
runtime=dest/'python_tcl_tk'
runtime.mkdir(exist_ok=True)
for source in [base/'LICENSE.txt',base/'LICENSE',*(base/'tcl').glob('*/license.terms')]:
    if source.is_file():
        shutil.copyfile(source,runtime/(source.parent.name+'_'+source.name))
(dest/'COMPONENTS.txt').write_text('\n'.join(notes)+'\nReview the collected notices and any bundled native libraries before distributing a binary.\n',encoding='utf-8')
