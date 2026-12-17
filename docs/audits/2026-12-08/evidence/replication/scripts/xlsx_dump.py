import sys, zipfile, re
import xml.etree.ElementTree as ET
p = sys.argv[1]
z = zipfile.ZipFile(p)
ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
ss = []
if 'xl/sharedStrings.xml' in z.namelist():
    r = ET.fromstring(z.read('xl/sharedStrings.xml'))
    for si in r.findall('m:si', ns):
        ss.append(''.join(t.text or '' for t in si.iter('{%s}t' % ns['m'])))
wb = ET.fromstring(z.read('xl/workbook.xml'))
names = [s.get('name') for s in wb.find('m:sheets', ns)]
sheets = sorted([n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml', n)], key=lambda s: int(re.findall(r'\d+', s)[-1]))
maxrows = int(sys.argv[2]) if len(sys.argv) > 2 else 40
for name, sh in zip(names, sheets):
    print('=== SHEET', name)
    r = ET.fromstring(z.read(sh))
    for i, row in enumerate(r.iter('{%s}row' % ns['m'])):
        if i >= maxrows: break
        vals = []
        for c in row.findall('m:c', ns):
            v = c.find('m:v', ns)
            if v is None: vals.append(''); continue
            t = c.get('t')
            vals.append(ss[int(v.text)] if t == 's' else v.text)
        print(' | '.join(vals))
