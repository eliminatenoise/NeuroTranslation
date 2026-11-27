"""S0: ranged download of the 18 static trials (archive trial code 0) of the physics-source training people.

Reads the member list (offsets, CRC-32, sizes) from the committed PROTOCOL.json, fetches each member's local header
and compressed bytes with HTTP range requests that stay inside that member, inflates it, checks CRC-32 and size, and
records URL, byte ranges, bytes and sha256 of every response and of every decoded file.
Standard library only. Usage: python -I download_static.py <PROTOCOL.json> <output dir> <record json>"""
import hashlib, json, struct, sys, time, urllib.error, urllib.request, zlib
from pathlib import Path

PROTOCOL_SHA = '6dc2af9f1b77c7e86ba86a607a57bccfb6de3da408571fb289a9f654cae4e13b'
URL = 'https://ndownloader.figshare.com/files/42450060'
UA = 'NeuroTranslation-physics-source-S0/1.0 (research; one request at a time)'
PAUSE_S = 1.0

proto_path, out_dir, record_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
raw = proto_path.read_bytes()
assert hashlib.sha256(raw).hexdigest() == PROTOCOL_SHA, 'PROTOCOL.json differs from the admitted version'
proto = json.loads(raw)
vc = proto['data_sources'][0]
assert vc['archive']['figshare_file_id'] == 42450060
members = vc['static_trials_planned_S0']['members']
training = set(proto['people']['training_known']['earlier_fit_role']) | set(proto['people']['training_known']['earlier_validation_role'])
never = set(proto['people']['never_used']['earlier_roster_test_group']) | {'SUBJ099'}
codes = [m['subject_code'] for m in members]
assert len(members) == 18 and set(codes) == training and len(set(codes)) == 18 and not (set(codes) & never)
for m in members:
    num = str(int(m['subject_code'][4:]))
    assert m['path'] == f'138_HealthyPiG_10.05/SUBJ{num}/SUBJ{num} (0).c3d', m['path']
assert sum(m['compressed_bytes'] for m in members) == vc['static_trials_planned_S0']['compressed_bytes_total']


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def resolve():
    """One HEAD request without following the redirect, to learn the storage host. Reads no archive byte."""
    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(URL, method='HEAD', headers={'User-Agent': UA})
    try:
        with opener.open(req, timeout=60) as r:
            return r.status, r.geturl()
    except urllib.error.HTTPError as e:
        loc = e.headers.get('Location')
        assert e.code in (301, 302, 303, 307, 308) and loc, f'unexpected status {e.code}'
        return e.code, loc


def get_range(url, first, last):
    """Fetch bytes first..last inclusive. Retries politely on 429/5xx."""
    for attempt in range(6):
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Range': f'bytes={first}-{last}'})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
                status, cr = r.status, r.headers.get('Content-Range')
            assert status == 206, f'server ignored the range (status {status})'
            assert cr and cr.startswith(f'bytes {first}-{last}/'), cr
            assert len(body) == last - first + 1
            time.sleep(PAUSE_S)
            return body, status, cr
        except urllib.error.HTTPError as e:
            if e.code == 429 or 500 <= e.code < 600:
                wait = float(e.headers.get('Retry-After') or 0) or 5.0 * 2 ** attempt
                time.sleep(min(wait, 300))
                continue
            raise
    raise RuntimeError('range request failed after retries')


out_dir.mkdir(parents=True, exist_ok=True)
status, location = resolve()
storage_host = location.split('/')[2]
time.sleep(PAUSE_S)
records = []
t0 = time.time()
for m in sorted(members, key=lambda m: m['local_header_offset']):
    off, csize = m['local_header_offset'], m['compressed_bytes']
    # 1. the fixed 30-byte local header of this member
    hdr, st1, cr1 = get_range(URL, off, off + 29)
    sig, ver, flags, method, mtime, mdate, crc, cs, us, n, x = struct.unpack('<IHHHHHIIIHH', hdr)
    assert sig == 0x04034B50 and method == 8, (hex(sig), method)
    # 2. name, extra field and compressed data: still inside this member
    first, last = off + 30, off + 30 + n + x + csize - 1
    body, st2, cr2 = get_range(URL, first, last)
    name = body[:n].decode('cp437')
    assert name == m['path'], (name, m['path'])
    data = body[n + x:]
    assert len(data) == csize
    dec = zlib.decompressobj(-15)
    plain = dec.decompress(data) + dec.flush()
    assert dec.eof and not dec.unused_data
    crc_ok = f'{zlib.crc32(plain):08x}' == m['zip_crc32']
    size_ok = len(plain) == m['expanded_bytes']
    assert crc_ok and size_ok, (m['subject_code'], crc_ok, size_ok)
    target = out_dir / f"{m['subject_code']}-static-0.c3d"
    target.write_bytes(plain)
    records.append({'subject_code': m['subject_code'], 'archive_member': m['path'],
                    'requests': [{'url': URL, 'range': f'bytes={off}-{off + 29}', 'status': st1, 'content_range': cr1,
                                  'bytes': len(hdr), 'sha256': hashlib.sha256(hdr).hexdigest()},
                                 {'url': URL, 'range': f'bytes={first}-{last}', 'status': st2, 'content_range': cr2,
                                  'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}],
                    'local_header': {'flags': flags, 'method': method, 'name_bytes': n, 'extra_bytes': x},
                    'compressed_bytes': csize, 'expanded_bytes': len(plain), 'zip_crc32': m['zip_crc32'],
                    'crc32_matched': crc_ok, 'size_matched': size_ok,
                    'decoded_sha256': hashlib.sha256(plain).hexdigest(), 'local_file': target.name})
    print(m['subject_code'], len(body) + len(hdr), 'bytes ok', flush=True)

total = sum(r['bytes'] for rec in records for r in rec['requests'])
summary = {'schema': 'physics-source-s0-downloads', 'what': 'static trials (archive trial code 0) of the 18 physics-source training people',
           'dataset': 'Van Criekinge healthy cohort, figshare 10.6084/m9.figshare.24192480.v1, CC0-1.0',
           'archive': '138_HealthyPiG.zip, figshare file 42450060', 'download_url': URL,
           'redirect_status': status, 'storage_host': storage_host,
           'protocol_json_sha256': PROTOCOL_SHA, 'members': len(records), 'requests': 2 * len(records),
           'bytes_received_total': total, 'compressed_member_bytes_total': sum(r['compressed_bytes'] for r in records),
           'all_crc32_and_sizes_matched': all(r['crc32_matched'] and r['size_matched'] for r in records),
           'reserved_or_test_bytes_requested': 0, 'wall_s': round(time.time() - t0, 1),
           'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'records': records}
record_path.write_text(json.dumps(summary, indent=1) + '\n')
print('total bytes', total, 'all matched', summary['all_crc32_and_sizes_matched'])
