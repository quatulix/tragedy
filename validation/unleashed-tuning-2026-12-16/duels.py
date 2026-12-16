"""Draw the two head-to-head samples in the same order and on a common scale."""
from pathlib import Path
import json

root = Path(__file__).parent
before = json.loads((root.parent / 'unleashed-2026-12-16/direct.json').read_bytes())
after = json.loads((root / 'direct.json').read_bytes())
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="336" viewBox="0 0 1040 336" font-family="Arial,sans-serif">',
       '<title>TRAGEDY: UNLEASHED gegen TRAGEDY · je 16 Partien</title>',
       '<rect width="1040" height="336" fill="#101d2b"/>']


def label(x, y, text, size, color='#f4f8fc', anchor='start', weight=400):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" '
               f'font-size="{size}" fill="{color}">{text}</text>')


muted = '#b7ccdf'
palette = ['#67dbb6', '#aec4dc', '#fb938d']
label(28, 42, 'UNLEASHED gegen die normale TRAGEDY', 28, weight=700)
label(28, 73, 'Warzone 2100  4.7.0    /    Medium    /    Gamma + Monocot    /    16.12.2026', 17, muted)
for i,(x,name) in enumerate([(212,'Siege'), (333,'Remis'), (465,'Niederlagen')]):
    out.append(f'<rect x="{x}" y="104" width="14" height="14" rx="3" fill="{palette[i]}"/>')
    label(x+22,117,name,17)
label(1008,117,'Punkte',17,muted,'end')
for i,(name,report) in enumerate([('Original',before),('Optimiert',after)]):
    row=report['unleashed']
    assert row['games']==16
    y=136+i*73
    label(28,y+34,name,22,'#ffcb71' if i else '#edf6fe',weight=700)
    x=210
    for j,key in enumerate(['wins','draws','losses']):
        count=row[key]
        if not count:
            continue
        width=40*count
        out.append(f'<rect x="{x}" y="{y}" width="{width-4}" height="52" rx="5" fill="{palette[j]}"/>')
        label(x+width/2-2,y+34,count,23,'#0b1c29','middle',700)
        x+=width
    score=("%.1f" % row['points']).replace('.',',')
    label(1008,y+34,score+' / 16',24,'#ffcb71' if i else '#edf6fe','end',700)
label(28,310,'Je 8 Partien pro Karte mit Seitenwechsel. Ein Remis nach 30 Spielminuten zählt einen halben Punkt.',17,muted)
(root / 'duels.svg').write_text('\n'.join(out+['</svg>'])+'\n', encoding='utf-8')
