"""Gain a SoundCue gives each wave player at a given RPM/throttle: cue VolumeMultiplier x mixer inputs x crossfade
weights x continuous-modulator volumes (UE: output = lerp(MinOut, MaxOut, clamp((in-MinIn)/(MaxIn-MinIn)))).
python cue_gain.py <cue.json> ... ; python cue_gain.py demo"""
import json, sys, math

def val(props, name, default=None):
    for p in props:
        if p.get('Name') == name: return p.get('Value')
    return default

def num(v, d=0.0):
    try: return float(v)
    except (TypeError, ValueError): return d

def modparams(props, name):
    s = val(props, name) or []
    g = {p['Name']: p.get('Value') for p in s}
    return dict(param=g.get('ParameterName'), default=num(g.get('Default'), 1.0), mi=num(g.get('MinInput'), 0.0),
                ma=num(g.get('MaxInput'), 1.0), mo=num(g.get('MinOutput'), 1.0), Mo=num(g.get('MaxOutput'), 1.0))

def modout(m, params):
    x = params.get(m['param'], m['default'])
    t = 0.0 if m['ma'] == m['mi'] else min(1, max(0, (x - m['mi']) / (m['ma'] - m['mi'])))
    return m['mo'] + (m['Mo'] - m['mo']) * t

def xfade(inp, x):
    g = {p['Name']: num(p.get('Value')) for p in inp}
    a, b, c, d, v = (g.get('FadeInDistanceStart', 0), g.get('FadeInDistanceEnd', 0), g.get('FadeOutDistanceStart', 0),
                     g.get('FadeOutDistanceEnd', 0), g.get('Volume', 1.0))
    if x < a or x > d: return 0.0
    if x < b: return v * (x - a) / (b - a)
    if x > c: return v * (1 - (x - c) / (d - c))
    return v

def evaluate(path, params):
    d = json.load(open(path)); ex = d['Exports']
    cue = ex[0]['Data']; out = {}
    def walk(i, g):
        if i <= 0 or g == 0: return
        e = ex[i - 1]; props = e.get('Data', []); name = e['ObjectName']
        kids = [c.get('Value') for c in (val(props, 'ChildNodes') or [])]
        if name.startswith('SoundNodeWavePlayer'): out[name] = out.get(name, 0) + g; return
        if name.startswith('SoundNodeBranch'):  # Starter false -> child 1? child 0 = true; skip starter
            if len(kids) > 1: walk(kids[1], g)
            return
        if name.startswith('SoundNodeMixer'):
            vols = [num(p.get('Value'), 1.0) for p in (val(props, 'InputVolume') or [])]
            for k, c in enumerate(kids): walk(c, g * (vols[k] if k < len(vols) else 1.0))
            return
        if name.startswith('SoundNodeModulatorContinuous'):
            walk(kids[0], g * modout(modparams(props, 'VolumeModulationParams'), params)); return
        if name.startswith('SoundNodeParamCrossFade'):
            pn = val(props, 'ParamName'); x = params.get(pn, 0)
            for k, inp in enumerate(val(props, 'CrossFadeInput') or []):
                if k < len(kids): walk(kids[k], g * xfade(inp['Value'], x))
            return
        for c in kids: walk(c, g)
    walk(val(cue, 'FirstNode'), num(val(cue, 'VolumeMultiplier'), 1.0))
    return out

if __name__ == '__main__':
    if sys.argv[1] == 'demo':
        m = dict(param='RPM', default=0, mi=1000, ma=3000, mo=1, Mo=3)
        assert abs(modout(m, {'RPM': 2000}) - 2) < 1e-9 and modout(m, {'RPM': 9e9}) == 3
        assert xfade([{'Name': 'FadeInDistanceStart', 'Value': 0}, {'Name': 'FadeInDistanceEnd', 'Value': 10},
                      {'Name': 'FadeOutDistanceStart', 'Value': 20}, {'Name': 'FadeOutDistanceEnd', 'Value': 30}], 25) == 0.5
        print('demo ok'); sys.exit()
    for f in sys.argv[1:]:
        print('==', f)
        for rpm, thr in ((800, 0), (2500, 0.5), (2500, 1), (4500, 1)):
            o = evaluate(f, {'RPM': rpm, 'Throttle': thr})
            tot = math.sqrt(sum(v * v for v in o.values()))
            print(f'  rpm {rpm:5} thr {thr:3}: ' + ' '.join(f'{k[-1]}={v:.2f}' for k, v in sorted(o.items())) + f'  | rms-sum {tot:.2f} ({20*math.log10(max(tot,1e-9)):+.1f} dB)')
