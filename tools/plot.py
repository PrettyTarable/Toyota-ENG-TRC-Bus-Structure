from pathlib import Path
import csv
root=Path(__file__).resolve().parents[1]/'analysis'
def read(p):
    with (root/p).open() as f:return list(csv.DictReader(f))
def start(h):
    global parts
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 {h}" font-family="Arial,sans-serif" fill="#112c43"><rect width="940" height="{h}" fill="#f5f8fc" rx="14"/>']
def label(x,y,t,size=15,color='#112c43',anchor='start'):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{t}</text>')
def save(p): (root/p).write_text('\n'.join(parts+['</svg>']))
start(413)
label(28,34,'ENG payloads  /  key on, engine off',23)
label(28,61,'Each cell shows 5VZ first, then 2UZ. A dot marks a bit that varied in that group.')
for j in range(12):label(133+j*68,91,11-j,14,'#486079','middle')
for i,r in enumerate(read('bit_counts.csv')):
    x,y=102+(i%12)*68,102+(i//12)*33
    if i%12==0: label(28,y+21,r['slot'],16)
    txt=' / '.join(r[e+'_state'].replace('mixed','·') for e in ['5VZ','2UZ'])
    c='#ffce88' if r['fixed_opposite']=='yes' else '#9ddcd3' if '·' in txt else '#e0e8f2'
    parts.append(f'<rect x="{x}" y="{y}" width="63" height="29" rx="4" fill="{c}"/>')
    label(x+31,y+20,txt,15,'#112c43','middle')
label(28,395,'Orange = fixed difference (22 bits)      Teal = variable      Gray = same fixed value      •      C vs S1, S2, S4, S5')
save('bits.svg')
start(376)
label(28,34,'ENG7 and NEO  /  2UZ, S3 buffer 2',23)
label(28,62,'NEO interval rate × 60',16,'#006d70')
label(271,62,'ENG7 fitted at +93 ms',16,'#b14a15')
label(890,62,'210 marker intervals',14,'#486079','end')
for i in range(5):
    y=305-i*54
    label(64,y+5,i*1000,13,'#486079','end')
    parts.append(f'<path d="M75 {y}H900" stroke="#cddbe8"/>')
for i in range(8):label(75+i*103,327,str(i)+' s',13,'#486079','middle')
for col,color,style in [('marker_rate_x60','#006d70',''),('prediction','#c04a16','stroke-dasharray="5 5"')]:
    pts=' '.join('%.2f,%.2f'%(75+float(r['marker_mid_us'])*.000103,305-float(r[col])*.054) for r in read('eng7_fit.csv'))
    parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3" {style}/>')
label(28,360,'Fit and lag selected on this buffer. The rate equals rpm only if the marker repeats once per revolution.',14)
save('speed.svg')
