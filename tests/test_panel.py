from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
import unittest
import re

ROOT=Path(__file__).resolve().parent.parent
class Panel(HTMLParser):
    def __init__(self):super().__init__();self.ids=[];self.tabs=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if 'id' in d:self.ids.append(d['id'])
        if 'data-tab' in d:self.tabs.append(d['data-tab'])
class PanelTests(unittest.TestCase):
    def test_ids_and_tabs(self):
        html=(ROOT/'panel.html').read_text(encoding='utf-8')
        p=Panel();p.feed(html)
        self.assertFalse([k for k,n in Counter(p.ids).items() if n>1])
        for tab in p.tabs:self.assertIn('page-'+tab,p.ids)
        self.assertIn('landscapeWorkspace',p.ids)
        self.assertIn('landscapeCapacity',html)
        self.assertNotRegex(html,r'<(?:script|link)[^>]+(?:src|href)\s*=\s*["\']https?://')
if __name__=='__main__':unittest.main()
