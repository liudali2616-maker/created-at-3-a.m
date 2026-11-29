from pathlib import Path
import wave
import numpy as np
root = Path(__file__).resolve().parent / '对白'
for path in sorted(root.glob('*.wav')):
    with wave.open(str(path), 'rb') as w:
        sr, ch, frames = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(frames), dtype='<i2').astype(float)
    win = round(.01 * sr)
    rms = np.array([np.sqrt(np.mean(x[i:i+win]**2)) for i in range(0, len(x), win)])
    threshold = max(50, rms.max() * .01)
    active = np.flatnonzero(rms >= threshold)
    silent = rms < threshold
    starts = np.where(np.diff(np.r_[False, silent, False].astype(int)) == 1)[0]
    ends = np.where(np.diff(np.r_[False, silent, False].astype(int)) == -1)[0]
    pauses = [(round(s*win/sr, 3), round(e*win/sr, 3)) for s,e in zip(starts,ends) if (e-s)*win/sr > .18]
    print(path.name, f'duration={frames/sr:.3f}s channels={ch}', 'active=', (round(active[0]*win/sr,3), round((active[-1]+1)*win/sr,3)), 'pauses=', pauses)
