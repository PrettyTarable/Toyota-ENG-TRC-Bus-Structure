"""Run with python tools/check.py [--logic] [--write]."""
from pathlib import Path
import csv, sys, collections
ROOT=Path(__file__).resolve().parents[1]
def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))
counts=collections.Counter()
states=collections.defaultdict(list)
total=cycles=samples=0
if '--logic' in sys.argv:
    import numpy as np
    from eng_trc_read import pairs
for folder in sorted((ROOT/'data').glob('*/*/frames.csv')):
    session=folder.parent.name
    ecu=folder.parent.parent.name
    rows=read(folder)
    grouped=collections.defaultdict(list)
    for r in rows:
        assert r['session']==session
        a,b,c,d=map(lambda x:int(x,16),r['measured_9bit_words_hex'].split())
        w=int(r['AB_hex'],16)
        assert 0<=a<256 and 256<=b<512 and a^c==255 and b^d==255 and w==(a<<8 | (b&255))
        line=r['line']
        counts[ecu,line]+=1
        grouped[int(r['buffer']),line].append(r)
        total+=1
    for (buf,line),group in sorted(grouped.items()):
        times=[int(x['start_us']) for x in group]
        assert all(a<b for a,b in zip(times,times[1:]))
        ws=[int(x['AB_hex'],16) for x in group]
        if line=='ENG':
            assert all((w>>12)==((ws[0]>>12)+i)%8 for i,w in enumerate(ws))
            if session in ['C','S1','S2','S4','S5']:
                for t,w in zip(times,ws):
                    if buf==1 and session in ('C','S1','S2') and t-times[0]<1000000:continue
                    states[ecu,w>>12].append(w)
        else:
            pattern=[0,0x231D,0,0x5000]
            assert any(all(w==pattern[(i+j)%4] for i,w in enumerate(ws)) for j in range(4))
    idx={(r['buffer'],r['start_us']):i for i,r in enumerate(rows) if r['line']=='ENG'}
    for c in read(folder.with_name('cycles.csv')):
        i=idx[c['buffer'],c['start_us']]
        assert [r['AB_hex'] for r in rows[i:i+8]]==[c['ENG'+str(k)] for k in range(8)]
        cycles+=1
    if '--logic' in sys.argv:
        for p in sorted(folder.parent.glob('logic-*.csv')):
            buf=int(p.stem.split('-')[1])
            start,n,d0,d1,d8,d9=np.loadtxt(p,skiprows=1,delimiter=',',dtype=np.int64).T
            assert start[0]==0 and min(n)>0 and np.array_equal(start[1:],np.cumsum(n)[:-1])
            samples+=sum(map(int,n))
            for line,v in [('ENG',d0+2*d1),('TRC',d8+2*d9)]:
                port=np.repeat(v.astype('u1'),n)
                t,w,*_=pairs(port,line,session.startswith('B'))
                g=grouped[buf,line]
                assert len(g)==len(t)
                for r,ts,words in zip(g,t,w):
                    assert list(ts)==[int(r[k]) for k in ('start_us','char2_us','char3_us','char4_us')]
                    assert list(words)==[int(x,16) for x in r['measured_9bit_words_hex'].split()]
            print(session,buf,'logic verified',flush=True)
assert total==44064 and cycles==3910
out=[]
for slot in range(8):
    for bit in reversed(range(12)):
        cells=[]
        for ecu in ['5VZ','2UZ']:
            values=states[ecu,slot]
            ones=sum((w>>bit)&1 for w in values)
            cells.extend([len(values),ones,'mixed' if 0<ones<len(values) else str(int(ones>0))])
        out.append([f'ENG{slot}',str(bit),f'0x{1<<bit:03X}',*map(str,cells),'yes' if {cells[2],cells[5]}=={'0','1'} else 'no'])
assert sum(r[-1]=='yes' for r in out)==22
dest=ROOT/'analysis/bit_counts.csv'
if '--write' in sys.argv:
    with dest.open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('slot bit mask 5VZ_n 5VZ_high 5VZ_state 2UZ_n 2UZ_high 2UZ_state fixed_opposite'.split())
        writer.writerows(out)
assert [list(r.values()) for r in read(dest)]==out
print(counts,total,'frames',cycles,'cycles, 22 opposing bits')
if '--logic' in sys.argv:print(samples,'sample instants')
