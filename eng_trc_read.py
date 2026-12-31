"""Offline reader for the 1 MS/s PicoScope 7 Toyota ENG/TRC captures in this study.
Python 3.10+, numpy and scipy. No vehicle interface, message transmission or DTC interpretation.
Use a new output directory each time. Pass only trusted PicoScope exports.
"""
import argparse
import csv
import re
import shutil
import tempfile
import zipfile
from contextlib import ExitStack
from pathlib import Path

import numpy as np
from scipy.io import loadmat
from scipy.ndimage import uniform_filter1d

KEYS = ['D0', 'D1', 'D8', 'D9', 'A', 'NEO', 'Length', 'Tinterval']
SCHEMAS = {
    'frames': 'session buffer line start_us char2_us char3_us char4_us AB_hex slot_hex measured_9bit_words_hex pair_check',
    'transitions': 'session buffer line slot_hex file_us from_first_ENG_in_buffer_us old_AB_hex new_AB_hex changed_mask_hex',
    'coverage': 'session buffer file duration_us line complete first_us last_us cycle_estimate_us slot_order_exceptions interior_unpaired_chars plus_frames minus_frames pair_disagreements',
    'centers': 'session buffer line decoded_frame_bit_centers same_logic_centers opposite_centers min_matching_samples_of_27 max_same_state_run_us low_returns_3us_or_longer',
    'low_returns': 'session buffer line start_us width_us initial_plus A_delta_V marker_interval_us fraction_of_marker_interval',
    'markers': 'session buffer first_edge_us next_edge_us marker_rate_times_60 low_returns_on_ENG',
    'cycles': 'session buffer start_us ENG0 ENG1 ENG2 ENG3 ENG4 ENG5 ENG6 ENG7 E0_B E1_low9 E2_low9 E4_B_bit7 E7_packed',
}


def buffers(path):
    def read(stream):
        d = loadmat(stream, variable_names=KEYS, squeeze_me=True)
        dt = float(d['Tinterval'])
        n = int(d['Length'])
        if not np.isclose(dt, 1e-6, rtol=1e-5, atol=1e-12):
            raise ValueError('Requires 1 MS/s raw samples')
        def vector(name):
            v = d[name].ravel()[:n]
            if len(v) != n or not np.isfinite(v).all():
                raise ValueError(f'Invalid channel {name}')
            return v
        ports = [((vector(x) > .5).astype('u1') | ((vector(y) > .5).astype('u1') << 1))
                 for x, y in [('D0','D1'),('D8','D9')]]
        a = vector('A') if 'A' in d else vector('NEO') if 'NEO' in d else None
        return a, ports
    if path.suffix.lower() == '.mat':
        yield path.name, read(str(path))
    elif path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as z:
            items = [i for i in z.infolist() if i.filename.lower().endswith('.mat') and
                     not i.filename.startswith('__MACOSX')]
            if not items or sum(i.file_size for i in items) > 4_000_000_000:
                raise ValueError('Missing MAT data or input too large')
            for item in sorted(items, key=lambda i: [int(p) if p.isdigit() else p.lower()
                                                     for p in re.split(r'(\d+)', i.filename)]):
                with z.open(item) as src, tempfile.TemporaryFile() as tmp:
                    shutil.copyfileobj(src, tmp, 1024 * 1024)
                    tmp.seek(0)
                    yield Path(item.filename).name, read(tmp)
    else:
        raise ValueError('Use a .mat file or ZIP of MAT files')


def read_line(signal, line, size=17):
    """Use measured 52 us cells. The 300 us test is followed by a lockout during each word."""
    sig = uniform_filter1d(signal.astype('f'), size=size) > .5
    edges = np.flatnonzero(sig[1:] != sig[:-1]) + 1
    cand = edges[(~sig[edges]) & (np.diff(edges, prepend=0) >= 300)]
    last = -900
    starts = []
    for t in cand:
        if t + 546 >= len(sig):
            break
        if t >= last + 600 and not sig[t + 26] and sig[t + 546]:
            starts.append(t)
            last = t
    s = np.asarray(starts, dtype=int)
    data = sig[s[:, None] + np.arange(1,10) * 52 + 26]
    v = data @ (1 << np.arange(9))
    ids = np.arange(max(0, len(s) - 3))
    gap = np.diff(s)
    lo, hi = (770,1280) if line == 'ENG' else (1010,3000)
    for j in range(3):
        ids = ids[(gap[ids+j] >= lo) & (gap[ids+j] <= hi)]
    valid = ((v[ids] < 256) & (v[ids+1] >= 256) &
             ((v[ids] ^ v[ids+2]) == 255) & ((v[ids+1] ^ v[ids+3]) == 255))
    ids = ids[valid]
    mat = ids[:, None] + np.arange(4)
    unpaired = int((ids[-1] - ids[0] + 4) - 4 * len(ids)) if len(ids) else 0
    return s[mat], v[mat], unpaired


def neo_marks(a):
    if a is None:
        return np.array([], dtype=int), np.array([], dtype=bool)
    edge = np.flatnonzero(np.diff(a >= 5)) + 1
    w = np.diff(edge)
    idx = np.flatnonzero((w >= 165) & (w <= 240) & (a[edge[:-1]] < 5))
    return edge[idx], np.diff(idx) == 24


def pairs(port, line, bench):
    if bench and line == 'ENG':
        sig = uniform_filter1d((port & 1).astype('f') - (port >> 1).astype('f'), size=17) > 0
        t, v, extra = read_line(sig, line, 3)
        return t, v, extra, '', '', '', np.full(len(t), 'bench combined')
    a, v, extra = read_line((port & 1).astype(bool), line)
    b, u, _ = read_line((port & 2) == 0, line)
    matches = np.zeros(len(a), dtype=bool)
    if len(b):
        j = np.minimum(np.searchsorted(b[:,0], a[:,0] - 22), len(b)-1)
        matches = (np.max(np.abs(b[j]-a), axis=1) <= 22) & np.all(v == u[j], axis=1)
    # Store plus-side frames and explicitly flag any without an independent minus-side match.
    return (a, v, extra, len(a), len(b), max(len(a),len(b))-int(matches.sum()),
            np.where(matches,'both','check wires'))


def count_order(ab, line):
    if line == 'ENG':
        return int(np.sum(np.diff(ab >> 12) % 8 != 1))
    expected = np.array([0,0x231D,0,0x5000])
    return min(int(np.sum(ab != expected[(np.arange(len(ab)) + i) % 4])) for i in range(4))


def return_events(port, start, end):
    # A same-state run straddling a normal transition is excluded from the low-return count.
    same = (port == 0) | (port == 3)
    e = np.flatnonzero(np.diff(same)) + 1
    if same[0]:
        e = e[1:]
    e = e[:len(e)//2*2].reshape(-1,2)
    e = e[(e[:,0] >= start) & (e[:,1] < end)]
    a, b = e.T
    w = b-a
    mask = (w >= 3) & (port[a] == 0) & (port[a-1] == port[b])
    return a[mask], w[mask], int(w.max(initial=0))


def raw_checks(port, t, v):
    # Test against the original, unfiltered port codes. Each record includes start and stop.
    centers = t.ravel()[:,None] + np.arange(11)*52 + 26
    words = v.ravel()
    bits = np.column_stack((np.zeros(len(words),int),
                            (words[:,None] >> np.arange(9)) & 1, np.ones(len(words),int)))
    expect = np.where(bits, 1, 2)
    raw = port[centers]
    uncertain = (raw == 0) | (raw == 3)
    wrong = (raw != expect) & ~uncertain
    agree = np.zeros_like(raw)
    for j in range(-13,14):
        agree += (port[centers+j] == expect)
    return raw.size, int(uncertain.sum()), int(wrong.sum()), int(agree.min())


def study(files, output):
    output.mkdir(exist_ok=False, parents=True)
    with ExitStack() as stack:
        csvs = {}
        for key, fields in SCHEMAS.items():
            handle = stack.enter_context((output / (key+'.csv')).open('w', newline='', encoding='utf-8'))
            csvs[key] = csv.writer(handle)
            csvs[key].writerow(fields.split())
        for session, path, bench, use_neo in files:
            for buf, (name, (a, ports)) in enumerate(buffers(path), start=1):
                if not use_neo:
                    a = None
                marks, valid = neo_marks(a)
                et0 = None
                for port,line in zip(ports,['ENG','TRC']):
                    t,v,extra,pos,neg,dis,check = pairs(port,line,bench)
                    ab = (v[:,0] << 8) | (v[:,1] & 255)
                    n = len(t)
                    if line == 'ENG' and n:
                        et0 = int(t[0,0])
                    if not n:
                        csvs['coverage'].writerow([session,buf,name,len(port),line,0,'','','','','',pos,neg,dis])
                        continue
                    cycle = ''
                    if len(t)>5:
                        cycle = round(np.polyfit(np.arange(n-1),t[1:,0],1)[0] * (8 if line=='ENG' else 4), 3)
                    csvs['coverage'].writerow([session,buf,name,len(port),line,n,t[0,0],t[-1,0],
                        cycle,count_order(ab,line),extra,pos,neg,dis])
                    prior = {}
                    for times,words,word,label in zip(t,v,ab,check):
                        slot = int(word >> 12)
                        csvs['frames'].writerow([session,buf,line,*times,f'0x{word:04X}',f'{slot:X}',
                            ' '.join(f'{i:03X}' for i in words),label])
                        if slot not in prior or prior[slot] != word:
                            before = prior.get(slot)
                            csvs['transitions'].writerow([session,buf,line,slot,times[0],
                                times[0]-et0 if et0 is not None else '',
                                f'0x{before:04X}' if before is not None else '', f'0x{word:04X}',
                                f'0x{word^before:04X}' if before is not None else ''])
                        prior[slot] = word
                    if line == 'ENG':
                        for j in np.where(ab >> 12 == 0)[0]:
                            b = ab[j:j+8]
                            if len(b) != 8 or not np.array_equal(b >> 12, np.arange(8)) or t[j+7,0]-t[j,0]>30000:
                                continue
                            csvs['cycles'].writerow([session,buf,t[j,0], *[f'0x{i:04X}' for i in b],
                                b[0]&255,b[1]&511,b[2]&511,(b[4]>>7)&1,((b[7]&3840)>>1)|(b[7]&127)])
                    if bench:
                        continue
                    times, widths, longest = return_events(port, int(t[0,0]), int(t[-1,-1])+560)
                    csvs['centers'].writerow([session,buf,line,*raw_checks(port,t,v),longest,len(times)])
                    for q, width in zip(times,widths):
                        i = np.searchsorted(marks,q,side='right')-1
                        period = phase = amp = ''
                        if a is not None and q >= 7:
                            amp = round(float(a[q+1]-a[q-7]),4)
                        if 0 <= i < len(valid) and valid[i]:
                            period = marks[i+1] - marks[i]
                            phase = round((q - marks[i])/period,7)
                        csvs['low_returns'].writerow([session,buf,line,q,width,port[q-1]&1,amp,period,phase])
                    if line == 'ENG':
                        for i in np.where(valid)[0]:
                            x,y = marks[i:i+2]
                            csvs['markers'].writerow([session,buf,x,y,round(60e6/(y-x),3),sum((times>=x)&(times<y))])
                print(session,buf,name,flush=True)


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('captures',nargs='+',type=Path)
    cli.add_argument('-o','--output',type=Path,required=True,help='New output directory')
    cli.add_argument('--bench',action='store_true',help='Combined detection for original noisy bench-only ENG data')
    cli.add_argument('--neo',action='store_true',help='Treat analog A as NEO volts if known connected')
    args=cli.parse_args()
    study([(f'T{i}',p,args.bench,args.neo) for i,p in enumerate(args.captures,1)],args.output)
