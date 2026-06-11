"""Generate simple notification chime WAV files for the reminder app."""
import math
import struct
import wave
import os

SAMPLE_RATE = 44100
DURATION = 1.0  # seconds for each segment


def sine(freq, duration, volume=0.5):
    """Generate sine wave samples."""
    n_samples = int(SAMPLE_RATE * duration)
    return [volume * math.sin(2 * math.pi * freq * t / SAMPLE_RATE) for t in range(n_samples)]


def envelope(samples, attack=0.01, decay=0.3):
    """Apply attack-decay envelope to avoid clicks."""
    total = len(samples)
    result = []
    for i, s in enumerate(samples):
        t = i / total
        if t < attack:
            env = t / attack
        else:
            env = max(0, 1 - (t - attack) / decay)
        result.append(s * env)
    return result


def save_wav(filename, samples):
    """Save samples to a WAV file."""
    max_val = max(abs(s) for s in samples)
    if max_val > 0:
        samples = [s / max_val * 0.9 for s in samples]  # normalize

    with wave.open(filename, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        for s in samples:
            val = int(max(-32767, min(32767, s * 32767)))
            w.writeframes(struct.pack('<h', val))


out_dir = os.path.dirname(os.path.abspath(__file__))

# ── Sound 1: Soft single chime (gentle, like a meditation bowl) ──
samples = envelope(sine(880, 1.5, 0.3), attack=0.02, decay=1.5)
save_wav(os.path.join(out_dir, 'sound1_gentle_chime.wav'), samples)

# ── Sound 2: Two-tone ding-dong (classic notification) ──
s1 = envelope(sine(800, 0.3, 0.4), attack=0.01, decay=0.3)
s2 = envelope(sine(1000, 0.3, 0.3), attack=0.01, decay=0.3)
save_wav(os.path.join(out_dir, 'sound2_ding_dong.wav'), s1 + s2)

# ── Sound 3: Ascending three-note chime (bright & cheerful) ──
notes = [
    envelope(sine(660, 0.25, 0.3), attack=0.01, decay=0.3),
    envelope(sine(880, 0.25, 0.3), attack=0.01, decay=0.3),
    envelope(sine(1100, 0.4, 0.25), attack=0.01, decay=0.5),
]
samples = []
for n in notes:
    samples.extend(n)
save_wav(os.path.join(out_dir, 'sound3_ascending_chime.wav'), samples)

# ── Sound 4: Gentle bell (soft, warm) ──
bell = []
for freq, vol in [(600, 0.35), (800, 0.25), (1200, 0.15), (1000, 0.1)]:
    bell.extend(envelope(sine(freq, 1.2, vol), attack=0.01, decay=1.0))
save_wav(os.path.join(out_dir, 'sound4_soft_bell.wav'), bell)

# ── Sound 5: Short crisp ping (minimal, modern) ──
p1 = envelope(sine(1200, 0.12, 0.4), attack=0.005, decay=0.12)
p2 = envelope(sine(1800, 0.08, 0.2), attack=0.005, decay=0.08)
save_wav(os.path.join(out_dir, 'sound5_crisp_ping.wav'), p1 + p2)

print("✅ 5 sound files generated in:", out_dir)
for f in sorted(os.listdir(out_dir)):
    if f.endswith('.wav'):
        size_kb = os.path.getsize(os.path.join(out_dir, f)) / 1024
        print(f"  🎵 {f} ({size_kb:.0f} KB)")
