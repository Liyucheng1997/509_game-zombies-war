"""Speaks data/lines.json: edge-tts voices, then ffmpeg for age, distance and the radio. python voice.py -> Art/audio/VO_*.mp3"""
import asyncio, edge_tts, os, sys, subprocess, tempfile; R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R + '/Tools'); from lines import L; O = R + '/Art/audio/'; os.makedirs(O, exist_ok=True)
V = dict(qin=('zh-CN-YunjianNeural', -10, -22, .955, 'equalizer=f=160:t=q:w=1:g=3,equalizer=f=3000:t=q:w=1.2:g=-2,highshelf=f=6500:g=-4'), man=('zh-CN-XiaoyiNeural', -4, 22, 1.055, 'highpass=f=190,equalizer=f=1100:t=q:w=1:g=-1.5'), con=('zh-CN-YunyangNeural', 6, -6, .98, 'highpass=f=120'), sol=('zh-CN-YunxiNeural', 0, -14, .97, 'highpass=f=90'), pa=('zh-CN-YunyangNeural', -16, -4, 1., 'highpass=f=300'), dad=('zh-CN-YunyangNeural', -8, -12, .96, 'highpass=f=90'))
RAD = 'highpass=f=380,lowpass=f=3100,acrusher=bits=9:mix=0.22:mode=log,acompressor=threshold=-24dB:ratio=6:attack=4:release=80:makeup=6,equalizer=f=1700:t=q:w=1.1:g=4'; PA = 'highpass=f=420,lowpass=f=2900,aecho=0.8:0.7:180|390|640:0.42|0.28|0.16,equalizer=f=1200:t=q:w=1:g=5'
async def one(l, sem):
    f = O + 'VO_' + l['id'] + '.mp3'
    if os.path.exists(f) or not l['t'].strip('…。 '): return
    v, r, p, sr, fl = V[l['who']]; r += l.get('rate', 0); p += l.get('pitch', 0); t = l['t'].replace('——', '，').replace('……', '，').strip('，') ; tmp = f'{tempfile.gettempdir()}/tc_{l["id"]}.mp3'
    async with sem:
        for a in range(4):
            try: await edge_tts.Communicate(t, v, rate=f'{r:+d}%', pitch=f'{p:+d}Hz').save(tmp); break
            except Exception as e:
                if a == 3: print('FAIL', l['id'], e); return
                await asyncio.sleep(1.5 * (a + 1))
        w = ',lowpass=f=4200,volume=0.72' if l.get('w') else ''; ch = f'silenceremove=start_periods=1:start_threshold=-46dB,areverse,silenceremove=start_periods=1:start_threshold=-46dB,areverse,asetrate=24000*{sr},aresample=48000,{fl}' + ({1: ',' + RAD, 2: ',' + PA}.get(l.get('r', 0), '')) + ',loudnorm=I=-18:TP=-2:LRA=9' + w + ',aresample=44100'; q = await asyncio.create_subprocess_exec('ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', ch, '-ac', '1', '-b:a', '64k', f); await q.wait(); os.remove(tmp)
async def main(): s = asyncio.Semaphore(6); await asyncio.gather(*[one(l, s) for l in L]); n = len([f for f in os.listdir(O) if f.startswith('VO_')]); print(n, 'voices of', len(L))
asyncio.run(main())
