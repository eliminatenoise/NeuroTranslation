"""Forecast measured grasp signals from the preceding eight 40 ms windows."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import sys
from threading import RLock

import numpy as np
import torch
from safetensors.torch import load_file

from grasp_compact import GraspNet
from grasp_context import ContextCorrection, EpisodeIngress

HERE = Path(__file__).resolve().parent
SOURCES = ('M1-A', 'M1-B', 'WAY')
MODES = ('neural', 'body', 'combined')
GROUP = {'muscle': slice(0,18), 'grip': slice(18,19), 'wrist': slice(19,22), 'electrodes': slice(22,86)}
MUSCLES = ('APL','BCPs','DLTa','DLTp','ECRB','ECU','EDC','FCR','FCU','FDI','FDPr','FDPu',
           'Hypoth','PECmaj','TCPlat','Thenar','brachioradialis','flexor digitorum')
HUMAN = (2,16,17,6,9)


def verified(folder, name, digest):
    path = folder / name
    with path.open('rb') as f:
        if file_digest(f,'sha256').hexdigest() != digest:
            raise ValueError('File fingerprint differs for ' + name)
    return path


def numeric(value, shape):
    if value is None:
        return np.full(shape, np.nan, np.float32)
    a = np.asarray(value, dtype=np.float32)
    if a.shape != shape or np.isinf(a).any():
        raise ValueError('Expected finite numbers or null with array shape ' + str(shape))
    return a


def scaled(raw, mean, sd):
    ok = np.isfinite(raw)
    z = np.where(ok, (raw - mean) / sd, 0.0)
    return np.concatenate((np.clip(z, -8, 8), ok.astype(np.float32)), axis=-1)


def earlier(source, trials, scales):
    if len(trials) > 8:
        raise ValueError('Use at most the eight most recent preceding trials.')
    ctx = np.zeros((8, 195), np.float32)
    elapsed = np.zeros(8, np.float32)
    good = np.zeros(8, bool)
    ages = []
    for i, trial in enumerate(trials, 8-len(trials)):
        age = float(trial['end_before_block_s'])
        if not np.isfinite(age) or age <= 0 or (ages and age >= ages[-1]):
            raise ValueError('Prior trials must end before the block and run from oldest to newest.')
        ages.append(age)
        if 'windows' in trial:
            raw = np.asarray(trial['windows'], np.float32)
            if raw.ndim != 3 or raw.shape[1:] != (8,64) or not len(raw) or np.isinf(raw).any():
                raise ValueError('Each prior trial needs an array of eight-bin neural windows.')
            values = scaled(raw, scales['n_mean'][source], scales['n_sd'][source])
            val, mask = values[:,:,:64].astype(float), values[:,:,64:].astype(bool)
            seen = np.maximum(mask.sum((0,1)),1)
            mean = (val * mask).sum((0,1)) / seen
            std = np.sqrt(((val - mean)**2 * mask).sum((0,1)) / seen)
            summary = np.r_[mean,std,mask.mean((0,1))]
        else:
            summary = numeric(trial['summary'], (192,))
            if (not np.isfinite(summary).all() or (summary[64:128] < 0).any()
                    or (summary[128:] < 0).any() or (summary[128:] > 1).any()):
                raise ValueError('An earlier summary needs valid means, spreads and observed fractions.')
        ctx[i,:192] = summary
        ctx[i,192+source] = 1
        elapsed[i], good[i] = -age, True
    return tuple(torch.from_numpy(a) for a in (ctx,elapsed,good))


class GraspForecaster:
    """One reusable model instance. A base folder enables the full recurrent methods."""
    def __init__(self, folder=HERE, base_folder=None, threads=4):
        self.folder = Path(folder)
        self.spec = json.loads((self.folder/'MODEL.json').read_bytes())
        self.base_folder = Path(base_folder) if base_folder else None
        self.threads = int(threads)
        if self.threads < 1:
            raise ValueError('Supply a positive CPU thread count.')
        for name,digest in self.spec['compact_files'].items():
            verified(self.folder,name,digest)
        self.scales = dict(np.load(self.folder/'scale.npz', allow_pickle=False))
        self.linear = dict(np.load(self.folder/'linear.npz', allow_pickle=False))
        self.compact = GraspNet().eval()
        self.compact.load_state_dict(load_file(str(self.folder/'compact.safetensors')))
        self.small = ContextCorrection(195).eval()
        self.small.load_state_dict(load_file(str(self.folder/'small-context.safetensors')))
        self.base = self.bridge = None
        self.lock = RLock()

    def load_research(self):
        if self.base is not None:
            return
        if self.base_folder is None:
            raise ValueError('This method needs the Research download and the publisher’s base folder. Pass --base FOLDER.')
        published = self.folder/'published'
        for name,digest in self.spec['research_files'].items():
            verified(self.folder,name,digest)
        sys.path.insert(0,str(published))
        import demo
        if Path(demo.__file__).resolve() != (published/'demo.py').resolve():
            raise ValueError('A different copy of the base loader is active.')
        manifest,_ = demo.self_test()
        if manifest['weights'][demo.MODEL_STATE]['sha256'] != self.spec['published_readout']:
            raise ValueError('Unexpected starting model.')
        self.base = demo.load_preview(self.base_folder,manifest,self.threads).eval().requires_grad_(False)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(self.spec['context_seed'])
            self.bridge = EpisodeIngress().eval()
        self.learned = load_file(str(self.folder/'grasp-recurrence.safetensors'))
        named = {'query': self.base.query}
        for name,obj in [('ingress',self.bridge),('native',self.base.backbone.native),
                         ('time',self.base.time_projection),('sensor_messages',self.base.backbone.sensor_messages)]:
            named.update({name+'.'+key: value for key,value in obj.named_parameters()})
        self.original = {}
        for key,value in self.learned.items():
            if named[key].shape != value.shape or named[key].dtype != value.dtype:
                raise ValueError('Incompatible tensor ' + key)
            self.original[key] = named[key].detach().clone()
        self.parameters = {key:named[key] for key in self.learned}
        self.active = 'frozen'
        self.heads = {}
        for kind in ('frozen','adapted'):
            head = ContextCorrection(2304).eval()
            head.load_state_dict(load_file(str(self.folder/(kind+'-head.safetensors'))))
            self.heads[kind] = head

    def state(self, kind, ctx, dt, present, passes):
        self.load_research()
        if self.active != kind:
            target = self.original if kind == 'frozen' else self.learned
            for key, param in self.parameters.items():
                param.copy_(target[key])
            self.active = kind
        return self.bridge(self.base,ctx,dt,present,passes)

    @torch.inference_mode()
    def predict(self, record, mode='combined', method='selected', passes=None):
        with self.lock:
            return self._predict(record, mode, method, passes)

    def _predict(self, record, mode, method, passes):
        if record.get('format') != 1 or record.get('source') not in SOURCES or mode not in MODES:
            raise ValueError('Choose format 1, a supported recording source and a listed input mode.')
        passes = self.spec['selected_passes'] if passes is None else passes
        if type(passes) is not int or passes < 1:
            raise ValueError('The recurrence depth must be a positive integer.')
        d = SOURCES.index(record['source'])
        needed = ('muscle','grip','wrist') if d == 2 else ('muscle','electrodes')
        rules = self.spec['choices'][str(d)][mode]
        if method != 'selected':
            if method not in ('linear','compact','small','frozen','adapted'):
                raise ValueError('Choose a listed method.')
            if mode == 'body' and method in ('small','frozen','adapted'):
                raise ValueError('The earlier-trial correction requires the neural input mode or both inputs.')
            rules = {g:method+'_'+mode for g in needed}
        times = numeric(record.get('history_end_ms'),(8,))
        if not np.array_equal(times, np.arange(-280,1,40)):
            raise ValueError('The eight 40 ms bins end at -280, -240, …, 0 ms relative to the issue time.')
        raw_n = numeric(record.get('neural') if mode != 'body' else None, (8,64))
        raw_b = numeric(record.get('body') if mode != 'neural' else None, (8,22))
        if not (np.isfinite(raw_n).any() or np.isfinite(raw_b).any()):
            raise ValueError('The requested mode has no observed input.')
        scales = self.scales
        n = scaled(raw_n,scales['n_mean'][d],scales['n_sd'][d])
        b = scaled(raw_b,scales['b_mean'][d],scales['b_sd'][d])
        x = np.r_[np.float32(1),n[:,:64].reshape(4,2,64).mean(1).ravel(),n[:,64:].mean(0),
                  b[:,:22].reshape(4,2,22).mean(1).ravel(),b[:,22:].mean(0)].astype(np.float32)
        past = record.get('earlier_trials',[]) if mode != 'body' else []
        ctx,dt,present = earlier(d,past,scales)
        domain = torch.tensor([d])
        vectors, states, calculated = {}, {}, {}
        average, sd = scales['y_mean'][d], scales['y_sd'][d]
        for group, rule in rules.items():
            if rule in calculated:
                continue
            if rule == 'mean':
                pred = average.copy()
            elif rule in ('last_body','velocity','last_count'):
                pred = average.copy()
                if rule == 'last_count':
                    pred[22:] = np.where(np.isfinite(raw_n[-1]), raw_n[-1]*.04, average[22:])
                else:
                    pred[:19] = np.where(np.isfinite(raw_b[-1,:19]),raw_b[-1,:19],average[:19])
                    pred[19:22] = (np.where(np.isfinite(raw_b[-1,19:22]),raw_b[-1,19:22]*2.5,average[19:22])
                                   if rule == 'velocity' else 0.0)
            else:
                kind, channel = rule.split('_')
                m = MODES.index(channel)
                anchor = x @ self.linear['ridge'][m,d]
                if kind == 'linear':
                    norm = anchor
                else:
                    if channel not in vectors:
                        z = self.compact.encode(torch.from_numpy(n[None]),torch.from_numpy(b[None]),domain,torch.tensor([m]))
                        vectors[channel] = z,(z @ self.compact.readout[d] + self.compact.bias[d])[0].numpy() + anchor
                    z,norm = vectors[channel]
                    if present.any() and kind != 'compact':
                        if kind == 'small':
                            state = ctx[present].mean(0,keepdim=True)
                            head = self.small
                        else:
                            if kind not in states:
                                states[kind] = self.state(kind,ctx,dt,present,passes)
                            state,head = states[kind],self.heads[kind]
                        norm = norm + head(state,z,domain)[0].numpy()
                pred = norm * sd + average
            if not np.isfinite(pred).all():
                raise ValueError('The forecast contains a nonfinite value.')
            calculated[rule] = pred
        physical = {group:calculated[rule][GROUP[group]] for group,rule in rules.items()}
        muscle = {MUSCLES[i]: float(physical['muscle'][i]) for i in (HUMAN if d == 2 else range(16))}
        result = dict(source=SOURCES[d], input_mode=mode, methods=rules, muscle_lead_ms=100,
                      previous_trials=int(present.sum()), native_passes_used=passes if states else 0,
                      muscle_source_units=muscle)
        if d == 2:
            result.update(grip_compression_N=-float(physical['grip'][0]), wrist_displacement_mm=physical['wrist'].tolist())
        else:
            result.update(electrode_lead_ms=40, expected_events_per_electrode=np.maximum(physical['electrodes'],0).tolist())
        return result


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('recording', nargs='?', type=Path, default=HERE/'example.json')
    p.add_argument('--base', type=Path)
    p.add_argument('--mode',choices=MODES,default='combined')
    p.add_argument('--method',choices=('selected','linear','compact','small','frozen','adapted'),default='selected')
    p.add_argument('--passes',type=int)
    args = p.parse_args()
    torch.set_num_threads(2)
    result = GraspForecaster(base_folder=args.base).predict(json.loads(args.recording.read_bytes()),args.mode,args.method,args.passes)
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__ == '__main__':
    main()
