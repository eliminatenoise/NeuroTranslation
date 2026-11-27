"""S0 part 0d: write S0-PART-0D-RECORD.json (simulated EMG: CR-EMG and the timed MyoGen MUAP set).

Reads only S0 logs (logs/emg/...) and the numeric timing records of the private MyoGen step (copied to
logs/emg/myogen/; the MyoGen outputs themselves stay private). Usage: python -I make_part0d_record.py <s0 dir>
"""
import hashlib
import json
import sys
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text())


def main():
    s0 = Path(sys.argv[1])
    e = s0 / 'logs' / 'emg'
    part0c = load(s0 / 'S0-PART-0C-RECORD.json')
    clean = load(e / 'CR-EMG-CLEAN-ROOM.json')
    chk = load(e / 'PART-0D-CR-EMG-CHECK.json')
    ref = load(e / 'EMG-REFERENCE.json')
    units = chk['units']
    myo = {p.stem: load(p) for p in sorted((e / 'myogen').glob('TIMING-*.json'))}
    det_logs = [json.loads(l) for p in sorted((e / 'lanes-3').glob('lane-*.log')) for l in p.read_text().splitlines() if l.startswith('{"body"')]
    b0 = [d['raw_sha256'] for d in det_logs if d['body'] == 'B0000']
    amap = chk['amplitude_map']['channels']
    cpu_per_walk_s = chk['timing']['cpu_s_per_walk_second_12_channels_median']
    corpus_walks = {'G4': 600 * 3, 'G1': 128 * 3, 'G3c': 32 * 3}
    cr_proj = {g: {'walks': n, 'core_hours': round(n * 12 * cpu_per_walk_s / 3600, 2)} for g, n in corpus_walks.items()}

    rec = {
        'schema': 'physics-source-s0-part0d-record',
        'protocol': part0c['protocol'],
        'scope': 'S0 part 0d, simulated EMG (PROTOCOL.md 7.6): the clean-room motor-unit EMG generator CR-EMG, its checks on the published-policy walk excitations and against the training-people EMG amplitude reference, and a timed MyoGen 0.11.0 surface MUAP set for one muscle in environment D in its own process (AGPL output private).',
        'test_group_bytes_opened': 0,
        'reserved_bytes_opened': 0,
        'test_group_bound': False,
        'measured_bytes_read_in_this_part': {
            'what': 'EMG channels of the 54 local walk files of the 18 known training people (consumed fit and validation roles), each checked against its PROTOCOL.json sha256 before reading; no other measured file',
            'walks': ref['walks_read'], 'people': len(ref['people']), 'all_sha256_matched': ref['all_sha256_matched']},
        'downloads_in_this_part': 'none (no data file downloaded). Read-only web pages for the MyoGen interface, after the CR-EMG freeze: pypi.org/project/myogen/0.11.0, nsquaredlab.github.io/MyoGen/auto_examples/01_basic/ (index, 04_simulate_muscle, 05_simulate_surface_muaps).',
        'corrections_of_admitted_protocol_touching_S0': part0c['corrections_of_admitted_protocol_touching_S0'],
        'cr_emg': {
            'file': 'cr_emg.py', 'sha256': chk['code_sha256']['cr_emg.py'], 'equals_frozen': chk['code_sha256']['cr_emg.py'] == clean['sha256_at_freeze'],
            'licence_class': 'clean (project code; imports hashlib, NumPy, SciPy only)',
            'label': 'simulated EMG, CR-EMG; uncalibrated before the amplitude map, calibrated after it (PROTOCOL.md 7.6)',
            'clean_room': clean,
            'protocol_parameters_implemented': {
                'recruitment': 'Fuglevand 1993, 120 units per muscle, recruitment range drawn per body and muscle in [30, 60]',
                'rate_coding_hz': [8, 35], 'isi_cv': [0.15, 0.25], 'muap': 'Hermite-Rodriguez orders 1 and 2 (Lo Conte et al. 1994)',
                'fat_mm': [2, 15], 'fat_from': 'body mass index, 2 mm at 18 to 15 mm at 34, linear, clipped',
                'conduction_velocity_m_s': [3.5, 5.0], 'electrodes': 'bipolar, 20 mm apart', 'sim_rate_hz': 10000,
                'band_hz': [20, 450], 'output_rate_hz': 1000, 'snr_db': [10, 30], 'gain': 'log-normal per body and channel, log-SD 0.3',
                'amplitude': 'quantile map per channel to the training-people RMS-per-20-ms-bin distribution, applied causally; clipped at the recording range +-1.25 V',
                'mapping': 'BF = bflh + bfsh, GAS = gaslat + gasmed (one pool per muscle, summed), RF = recfem, ST = semiten, TA = tibant, VL = vaslat; ERS only with torso muscles (G3c, G3f), masked otherwise'},
            'choices_not_fixed_by_the_protocol': [
                'units per muscle 120 (Fuglevand 1993); peak rate 35 Hz for the first unit falling by 10 Hz to the last; rate gain 1 Hz per excitation unit',
                'action-potential amplitude proportional to the recruitment threshold, attenuated as exp(-depth / 10 mm); unit depth 0-15 mm below the muscle surface plus fat and 1 mm skin',
                'time scale lambda = sqrt(depth^2 + (6 mm)^2) / conduction velocity; conduction velocity rising with recruitment order',
                'each potential starts 1 ms after its discharge, centre 3.5 lambda later (exact causality)',
                'first discharge after (re)recruitment uniformly inside the recruiting 10 ms control step, at least 1/PFR after the last discharge',
                'signal-to-noise ratio relative to the channel RMS at constant excitation 0.2',
                'the amplitude map uses a causal 20-sample RMS; its target is the walking-scale EMG input (RMS volts per 20 ms bin of original voltages)'],
            'checks': {
                'units': {k: units[k] for k in ('shapes', 'recruitment', 'rate_range_hz', 'discharge_statistics', 'drawn_ranges_64_pools', 'pass')},
                'one_tick_future_replacement': chk['future_replacement'],
                'determinism': {'B0000_raw_sha256_two_processes': b0, 'equal': len(b0) == 2 and b0[0] == b0[1]},
                'amplitude_map_against_measured': {'what': 'demo bodies B0000-B0015 (EMG parameters only) on the nominal-body policy walk excitations; map fitted per channel on the pooled demo, target all 18 training people',
                                                   'ks_bin_rms_range': [min(v['ks_bin_rms_mapped_vs_measured'] for v in amap.values()), max(v['ks_bin_rms_mapped_vs_measured'] for v in amap.values())],
                                                   'quantile_ratio_range_p05_to_p95': [min(min(v['quantile_ratio_sim_over_measured'].values()) for v in amap.values()), max(max(v['quantile_ratio_sim_over_measured'].values()) for v in amap.values())],
                                                   'channels': amap},
                'lags_nominal_body': {'definition': 'lag maximising the correlation with the causal 20-sample RMS envelope (the envelope itself delays by about 10 ms); activation from MuJoCo muscle activation dynamics (10 ms / 40 ms)', 'channels': chk['lags_nominal_body']},
                'masked_channels_on_myoleg': chk['masked_channels']},
            'measured_reference': {'file': 'logs/emg/EMG-REFERENCE.json', 'sha256': sha(e / 'EMG-REFERENCE.json'),
                                   'feature': ref['feature'], 'padding_bins_left_out': {ch: v.get('all_zero_bins_left_out') for ch, v in ref['channels'].items()},
                                   'channels_people': {ch: v['people'] for ch, v in ref['channels'].items()},
                                   'median_frequency_hz': {ch: v['median_frequency_hz']['median_over_people'] for ch, v in ref['channels'].items()},
                                   'between_person_sd_log_median': {ch: v['between_person_sd_of_log_median_bin_rms'] for ch, v in ref['channels'].items()}},
            'timing': {**chk['timing'], 'corpus_projection_at_this_rate': cr_proj,
                       'note': 'CPU seconds on shared CPUs 17-20 while other tracks ran on CPUs 16-31; an earlier unloaded run took 0.34 s per walk-second. Each walk re-runs a 2 s calibration per pool; caching it per body would cut the cost.'}},
        'myogen': {
            'environment': 'D (MyoGen 0.11.0, NEURON 8.2.7), own process, CPU-pinned, GPU off',
            'licence_class': 'agpl', 'outputs': 'private/myogen/out (MUAP arrays); driver script private/myogen/code (imports MyoGen, never committed)',
            'interface_learned_from': 'published MyoGen documentation pages and inspect.signature / dir() of the installed package; no MyoGen implementation code was read; all after the CR-EMG freeze',
            'timing_records': myo},
        'outputs_sha256': {},
    }
    outputs = ['cr_emg.py', 'emg_reference.py', 'emg_part0d.py', 'run_emg_lanes.sh', 'make_part0d_record.py',
               'logs/emg/CR-EMG-WRITING-STARTED.txt', 'logs/emg/CR-EMG-CLEAN-ROOM.json', 'logs/emg/UNITS.json',
               'logs/emg/EMG-REFERENCE.json', 'logs/emg/PART-0D-CR-EMG-CHECK.json', 'logs/emg/MYOLEG-ACTUATORS.json',
               'logs/emg/JOBS-1.txt', 'logs/emg/failed-run-1/ROUNDING-CHECK.json']
    outputs += [str(p.relative_to(s0)) for p in sorted((e / 'myogen').glob('*.json'))]
    rec['outputs_sha256'] = {o: sha(s0 / o) for o in outputs if (s0 / o).exists()}
    rec['outputs_missing'] = [o for o in outputs if not (s0 / o).exists()]
    extra = s0 / 'logs' / 'emg' / 'PART-0D-DECISIONS.json'
    if extra.exists():
        rec.update(load(extra))
        rec['outputs_sha256']['logs/emg/PART-0D-DECISIONS.json'] = sha(extra)
    (s0 / 'S0-PART-0D-RECORD.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(sha(s0 / 'S0-PART-0D-RECORD.json'))


if __name__ == '__main__':
    main()
