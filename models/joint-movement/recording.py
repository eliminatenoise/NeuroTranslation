"""Convert a measurement history to inputs for the joint movement model."""
import numpy as np

from population import NAMES, population, power_bands

SOURCES = ('M1-A', 'M1-B', 'WAY', 'B1', 'HVC')
MODES = ('neural', 'body', 'combined')
BIN_ENDS = list(range(-280, 1, 40))
GROUPS = (
    {'muscle': (0,18), 'events': (22,86)},
    {'muscle': (0,18), 'events': (22,86)},
    {'muscle': (0,18), 'grip': (18,19), 'wrist': (19,22)},
    {'song': (0,8), 'events': (8,93)},
    {'song': (0,8), 'population': (8,20)},
)
MUSCLES = ('APL','BCPs','DLTa','DLTp','ECRB','ECU','EDC','FCR','FCU','FDI','FDPr',
           'FDPu','Hypoth','PECmaj','TCPlat','Thenar','brachioradialis','flexor digitorum')
HUMAN = (2,16,17,6,9)


def matrix(value, width, missing=False):
    if value is None:
        return np.full((8,width), np.nan, np.float32)
    result = np.asarray(value, dtype=np.float32)
    if result.shape != (8,width) or np.isinf(result).any() or (not missing and np.isnan(result).any()):
        raise ValueError(f'Expected eight rows containing {width} readings each.')
    return result


def scale(raw, mean, sd, keep_mask=False):
    present = np.isfinite(raw)
    out = np.clip(np.where(present, (raw-mean)/sd, 0.), -8, 8).astype(np.float32)
    return np.concatenate((out,present.astype(np.float32)),axis=-1) if keep_mask else out


def sound(row, rate):
    if 'band_energy' in row and 'microphone_samples' in row:
        raise ValueError('Choose either microphone samples or band energies for a window.')
    if 'microphone_samples' in row:
        x = np.asarray(row['microphone_samples'], dtype=np.float64)
        step = rate//25
        if row.get('sample_rate_hz') != rate or x.shape != (8*step,) or not np.isfinite(x).all():
            raise ValueError(f'Supply 320 ms of finite original microphone samples at {rate} Hz.')
        return power_bands(x.reshape(8,step)[:,-step//2:],rate)
    value = matrix(row.get('band_energy'),8)
    if not np.isfinite(value).all() or (value<0).any():
        raise ValueError('Sound input needs eight nonnegative log-power values per interval.')
    return value


def bird_events(row,d):
    counts = row.get('event_counts')
    summary = row.get('population_summary')
    if d==4 and counts is None and summary is not None:
        pop = matrix(summary,12)
        if not np.isfinite(pop).all() or (pop<0).any() or (pop[:,2:4]>1).any():
            raise ValueError('Population summaries require 12 nonnegative descriptors and fractions from zero to one.')
        return np.zeros((8,1),np.float32), pop
    if summary is not None:
        raise ValueError('Use electrode counts for B1 or one representation of the HVC population.')
    c = np.asarray(counts, dtype=np.float32)
    if (c.ndim!=2 or c.shape[0]!=8 or c.shape[1]<1 or (d==3 and c.shape[1]!=85)
            or not np.isfinite(c).all() or (c<0).any() or not np.array_equal(c,np.rint(c))):
        raise ValueError('Supply eight rows of nonnegative integer counts in local channel order.')
    rates = c*25 if d==3 else np.zeros((8,1),np.float32)
    return rates, population(c)


def pair_means(a):
    return a.reshape(4,2,-1).mean(1).ravel()


def measurements(row,d,s,mode):
    use_n, use_b = mode!='body', mode!='neural'
    if d<3:
        rn = matrix(row.get('neural') if use_n else None,64,True)
        rb = matrix(row.get('body') if use_b else None,22,True)
        if not (np.isfinite(rn).any() or np.isfinite(rb).any()):
            raise ValueError('The requested mode contains no observed electrical or body reading.')
        n = scale(rn,s['n_mean'],s['n_sd'],True)
        b = scale(rb,s['b_mean'],s['b_sd'],True)
        p = np.zeros((8,1),np.float32)
        x = np.r_[np.float32(1),pair_means(n[:,:64]),n[:,64:].mean(0),
                  pair_means(b[:,:22]),b[:,22:].mean(0)].astype(np.float32)
        anchor = np.stack([x@weight for weight in s['ridge']])
        return (n,b,p,anchor,rb[-1],rn[-1]*.04,rn[3]*.04)
    if use_n:
        rates,raw_pop = bird_events(row,d)
    else:
        rates = np.zeros((8,85 if d==3 else 1),np.float32)
        raw_pop = np.zeros((8,12),np.float32)
    raw_sound = sound(row,25000 if d==3 else 30000) if use_b else np.zeros((8,8),np.float32)
    n = scale(rates,s['neural_mean'],s['neural_sd']) if d==3 else rates
    b = scale(raw_sound,s['sound_mean'],s['sound_sd'])
    p = scale(raw_pop,s['pop_mean'],s['pop_sd'])
    x = np.r_[pair_means(n if d==3 else p),pair_means(b)].astype(np.float32)
    anchor = np.stack([x@weight+bias for weight,bias in zip(s['weights'],s['offset'],strict=True)])
    latest = rates[-1]*.04 if d==3 else raw_pop[-1]
    return n,b,p,anchor,raw_sound[-1],latest,latest


def load_recording(record,scales,mode):
    source = record.get('source')
    if source not in SOURCES or mode not in MODES or record.get('format')!=1 or record.get('history_end_ms')!=BIN_ENDS:
        raise ValueError('Choose a supported source and input mode and supply the eight history-bin end times.')
    d = SOURCES.index(source)
    windows = record.get('windows')
    if not isinstance(windows,list) or not windows:
        raise ValueError('Supply at least one measurement window from one recording.')
    times = np.asarray([w['time_s'] for w in windows], dtype=np.float64)
    trials = [w['trial'] for w in windows]
    if not all(type(v) is int for v in trials) or not np.isfinite(times).all() or (np.diff(times)<=0).any():
        raise ValueError('Use integer trial IDs and strictly increasing times in seconds on one recording clock.')
    starts = np.r_[True,np.diff(trials)!=0]
    if len(set(np.asarray(trials)[starts]))!=starts.sum():
        raise ValueError('Keep all windows from each trial together in recorded order.')
    if d==4 and mode!='body':
        roster_width=None
        for w in windows:
            counts=w.get('event_counts')
            if counts is None:continue
            if (not isinstance(counts,(list,tuple,np.ndarray)) or np.ndim(counts)!=2
                    or len(counts)!=8 or len(counts[0])<1):
                raise ValueError('HVC counts require eight rows from the same local cluster roster.')
            width=len(counts[0])
            if roster_width is not None and width!=roster_width:
                raise ValueError('The number of local HVC clusters must stay the same across recording windows.')
            roster_width=width
    data = list(zip(*(measurements(w,d,scales,mode) for w in windows),strict=True))
    result = dict(zip(('n','b','pop','anchor','last','events','delayed_events'),map(np.stack,data),strict=True))
    result['anchor'] = result['anchor'].transpose(1,0,2)
    result.update(time=times, trial=np.asarray(trials), elapsed=[w.get('elapsed_s') for w in windows])
    return result


def report_values(d,v):
    if d<3:
        out = {'muscle_source_units':{MUSCLES[j]:float(v[j]) for j in (HUMAN if d==2 else range(16))}}
        if d==2:
            out.update(grip_compression_N=-float(v[18]),wrist_displacement_mm=v[19:22].tolist())
        else:
            out['expected_events_per_electrode']=np.maximum(0,v[22:]).tolist()
        return out
    output={'band_energy':v[:8].tolist()}
    if d==3:
        output['expected_events_per_electrode']=np.maximum(0,v[8:]).tolist()
    else:
        z=np.maximum(0,v[8:]).copy()
        z[2:4]=np.minimum(z[2:4],1.)
        output['population']={name:float(x) for name,x in zip(NAMES,z,strict=True)}
    return output
