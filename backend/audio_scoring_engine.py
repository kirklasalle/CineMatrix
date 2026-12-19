"""
CineMatrix Studio — Ambient Cinematic Scoring & Foley SFX Generator.
Synthesizes procedural genre-matched cinematic background music and foley sound
effects using vectorized NumPy DSP (16-bit 44.1 kHz stereo PCM WAV).
"""
import io
import logging
import wave

import numpy as np

try:
    from security_utils import clamp_duration  # type: ignore
except ImportError:
    from backend.security_utils import clamp_duration  # type: ignore

logger = logging.getLogger(__name__)

SAMPLE_RATE = 44100  # 44.1 kHz CD-quality audio

SCORE_PRESETS = {
    "cinematic_epic": {
        "name": "Cinematic Epic",
        "tempo": 90,
        "base_freq": 55.0,  # A1
        "chords": [[55, 82.4, 110], [49, 73.4, 98], [43.6, 65.4, 87.3], [55, 82.4, 110]],
        "description": "Deep sub-bass drone with slow atmospheric orchestral swells.",
    },
    "noir_jazz": {
        "name": "Noir Melancholy",
        "tempo": 70,
        "base_freq": 65.4,  # C2
        "chords": [[65.4, 98.0, 116.5, 155.5], [58.27, 87.3, 103.8, 138.6], [51.9, 77.8, 92.5, 123.5]],
        "description": "Minor 7th dark jazz harmony with subtle warm vinyl warmth.",
    },
    "synthwave_thriller": {
        "name": "Cyberpunk Synthwave",
        "tempo": 115,
        "base_freq": 65.4,
        "chords": [[65.4, 130.8, 196.0], [77.78, 155.5, 233.0], [58.27, 116.5, 174.6]],
        "description": "Pulsing 80s analog synthesizer arpeggio and bass drive.",
    },
    "orchestral_drama": {
        "name": "Warm Orchestral Drama",
        "tempo": 65,
        "base_freq": 110.0,
        "chords": [[110, 138.6, 164.8, 220], [98, 123.5, 146.8, 196], [87.3, 110, 130.8, 174.6]],
        "description": "Lush string ensemble pads with emotional harmonic movement.",
    },
    "horror_ambient": {
        "name": "Horror & Suspense Drone",
        "tempo": 50,
        "base_freq": 43.6,  # F1
        "chords": [[43.6, 46.25, 61.7], [41.2, 43.6, 58.2]],
        "description": "Dissonant low-frequency cluster drone and eerie high harmonic glimmers.",
    },
    "action_percussion": {
        "name": "Tactical Action Pulse",
        "tempo": 130,
        "base_freq": 60.0,
        "chords": [[60, 90, 120], [60, 80, 120]],
        "description": "Rhythmic cinematic drum pulse with filtered bass transients.",
    },
}

FOLEY_PRESETS = {
    "rain_storm": {"name": "Thunderstorm & Rain Ambience", "type": "noise", "duration": 4.0},
    "gunshot_reverb": {"name": "Pistol Shot with Tail Echo", "type": "impulse", "duration": 2.0},
    "footsteps_corridor": {"name": "Paced Leather Footsteps", "type": "footsteps", "duration": 3.0},
    "door_creak": {"name": "Heavy Iron Door Creak", "type": "creak", "duration": 2.5},
    "cinematic_boom": {"name": "Sub-Bass Cinematic Hit (Braam)", "type": "braam", "duration": 3.0},
}


def _pack_stereo_wav(left: np.ndarray, right: np.ndarray) -> bytes:
    """Interleave normalized [-1.0, 1.0] stereo float arrays into 16-bit 44.1 kHz WAV bytes."""
    l_pcm = (np.clip(left, -1.0, 1.0) * 32760.0).astype("<i2")
    r_pcm = (np.clip(right, -1.0, 1.0) * 32760.0).astype("<i2")
    stereo = np.empty(l_pcm.size * 2, dtype="<i2")
    stereo[0::2] = l_pcm
    stereo[1::2] = r_pcm

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(stereo.tobytes())
    return buf.getvalue()


class AudioScoringEngine:
    """Procedural audio synthesis engine for cinematic scores and foley sound effects."""

    @staticmethod
    def generate_score_track(preset_key: str = "cinematic_epic", duration_seconds: float = 12.0) -> bytes:
        """
        Synthesizes a stereo 44.1 kHz WAV background score track using vectorized NumPy DSP.
        Clamps duration to [0.5s, 60.0s] to prevent memory/CPU exhaustion.
        """
        safe_duration = clamp_duration(duration_seconds, min_s=0.5, max_s=60.0, default=12.0)
        preset = SCORE_PRESETS.get(preset_key, SCORE_PRESETS["cinematic_epic"])
        total_samples = max(1, int(SAMPLE_RATE * safe_duration))
        chord_list = preset["chords"]
        n_chords = len(chord_list)

        t = np.arange(total_samples, dtype=np.float64) / SAMPLE_RATE
        left = np.zeros(total_samples, dtype=np.float64)
        right = np.zeros(total_samples, dtype=np.float64)

        seg_len = total_samples / n_chords
        xfade = min(int(SAMPLE_RATE * 0.05), max(1, int(seg_len * 0.1)))

        for c_idx, active_chord in enumerate(chord_list):
            start = int(c_idx * seg_len)
            end = total_samples if c_idx == n_chords - 1 else int((c_idx + 1) * seg_len)
            if end <= start:
                continue

            seg_t = t[start:end]
            seg_l = np.zeros_like(seg_t)
            seg_r = np.zeros_like(seg_t)
            chord_n = len(active_chord)

            for f_idx, freq in enumerate(active_chord):
                two_pi_f = 2.0 * np.pi * float(freq)
                wave_val = (
                    0.50 * np.sin(two_pi_f * seg_t)
                    + 0.25 * np.sin(2.0 * two_pi_f * seg_t)
                    + 0.10 * np.sin(3.0 * two_pi_f * seg_t)
                )
                pan = f_idx / max(1, chord_n - 1)
                seg_l += wave_val * (1.0 - pan * 0.5)
                seg_r += wave_val * (0.5 + pan * 0.5)

            seg_l /= chord_n
            seg_r /= chord_n

            # Smooth chord-boundary micro-envelope to prevent click transients
            seg_env = np.ones_like(seg_t)
            if xfade > 1 and seg_env.size > 2 * xfade:
                if c_idx > 0:
                    seg_env[:xfade] = np.linspace(0.0, 1.0, xfade)
                if c_idx < n_chords - 1:
                    seg_env[-xfade:] = np.linspace(1.0, 0.0, xfade)

            left[start:end] += seg_l * seg_env
            right[start:end] += seg_r * seg_env

        # Breathing tremolo LFO + master fade-in / fade-out envelope
        lfo = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.5 * t)
        fade_len = max(1e-6, min(1.5, safe_duration * 0.2))
        env = np.minimum(1.0, np.minimum(t / fade_len, (safe_duration - t) / fade_len))
        env = np.clip(env, 0.0, 1.0)

        left = left * lfo * env * 0.7
        right = right * lfo * env * 0.7
        return _pack_stereo_wav(left, right)

    @staticmethod
    def generate_foley_sfx(sfx_key: str = "cinematic_boom") -> bytes:
        """
        Synthesizes a stereo 44.1 kHz foley sound effect (WAV) using vectorized NumPy DSP.
        """
        preset = FOLEY_PRESETS.get(sfx_key, FOLEY_PRESETS["cinematic_boom"])
        duration = clamp_duration(preset.get("duration", 2.5), min_s=0.2, max_s=15.0, default=2.5)
        total_samples = max(1, int(SAMPLE_RATE * duration))
        t = np.arange(total_samples, dtype=np.float64) / SAMPLE_RATE
        rng = np.random.default_rng(seed=42)

        kind = preset["type"]
        if kind == "braam":
            freq = 80.0 * np.exp(-t * 2.0) + 35.0
            phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
            val = np.sin(phase) * np.exp(-t * 1.5) + 0.3 * np.sin(2.5 * phase) * np.exp(-t * 3.0)
            left = right = val
        elif kind == "noise":
            # Filtered rain ambience + low thunder rumble
            white_l = rng.standard_normal(total_samples)
            white_r = rng.standard_normal(total_samples)
            kernel = np.ones(12) / 12.0
            rain_l = np.convolve(white_l, kernel, mode="same") * 0.35
            rain_r = np.convolve(white_r, kernel, mode="same") * 0.35
            thunder_env = np.exp(-((t - duration * 0.35) ** 2) / 0.18)
            thunder = np.sin(2.0 * np.pi * 48.0 * t + 0.4 * np.sin(2.0 * np.pi * 6.0 * t)) * thunder_env * 0.5
            left = rain_l + thunder
            right = rain_r + thunder * 0.9
        elif kind == "impulse":
            # Sharp broadband gunshot crack + exponentially decaying stereo reverb tail
            noise_l = rng.standard_normal(total_samples)
            noise_r = rng.standard_normal(total_samples)
            crack = np.where(t < 0.04, np.exp(-t * 60.0), 0.0)
            tail = np.exp(-t * 4.5) * 0.35
            thump = np.sin(2.0 * np.pi * 110.0 * t) * np.exp(-t * 25.0) * 0.6
            left = noise_l * (crack + tail) + thump
            right = noise_r * (crack + tail) + thump
        elif kind == "footsteps":
            step_phase = (t * 2.0) % 1.0
            active = step_phase < 0.1
            impact = np.where(active, np.sin(2.0 * np.pi * 90.0 * step_phase) * (1.0 - step_phase * 10.0), 0.0)
            scuff = np.where(active, rng.standard_normal(total_samples) * 0.15 * (1.0 - step_phase * 10.0), 0.0)
            left = right = impact + scuff
        else:
            # Creak: frequency-swept resonant metallic groan
            freq = 140.0 + 180.0 * np.sin(2.0 * np.pi * 1.4 * t)
            phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
            val = (0.6 * np.sin(phase) + 0.35 * np.sin(2.3 * phase)) * np.exp(-t * 0.8)
            left = right = val

        return _pack_stereo_wav(left * 0.8, right * 0.8)
