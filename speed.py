"""Exploratory fit on the second S3 buffer. Requires NumPy."""
import numpy as np, csv
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def rows(p):
    with (root/p).open() as f:
        return [x for x in csv.DictReader(f) if x['buffer']=='2']
r=rows('analysis/neo_markers.csv')
t=np.array([(int(x['first_edge_us'])+int(x['next_edge_us']))/2 for x in r])
y=np.array([float(x['marker_rate_times_60']) for x in r])
w=[x for x in rows('data/2UZ/S3/frames.csv') if x['line']=='ENG' and x['slot_hex']=='7']
ts=np.array([int(x['start_us']) for x in w])
ab=np.array([int(x['AB_hex'],16) for x in w])
v=((ab&0xf00)>>1)|(ab&127)
# Same markers at every tested lag. Avoid extrapolation.
ok=(t>=ts[0]) & (t+200000<=ts[-1])
t,y=t[ok],y[ok]
def score(lag):
    x=np.interp(t+lag,ts,v)
    return np.corrcoef(x,y)[0,1],lag
corr,lag=max(score(i) for i in range(0,200001,1000))
x=np.interp(t+lag,ts,v)
a,b=np.polyfit(x,y,1)
print(len(x),score(0),corr,lag,a,b,np.median(abs(y-(x*a+b))))
with (root/'analysis/eng7_fit.csv').open('w') as f:
    z=csv.writer(f,lineterminator='\n');z.writerow('marker_mid_us marker_rate_x60 eng7_time_us packed_interpolated prediction residual'.split())
    for i,j,k in zip(t,y,x):z.writerow([i,round(j,3),i+lag,round(k,3),round(k*a+b,3),round(j-k*a-b,3)])
