"""Studio 48 kHz audio generator: neural conversational TTS + FFmpeg mastering + sidechain-ducked SFX bed."""

from __future__ import annotations

import asyncio
import math
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

import edge_tts
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "demo_video" / "public" / "audio"
TMP_AUDIO_DIR = AUDIO_DIR / "_tmp_raw"
SAMPLE_RATE = 48000
FPS = 30
VOICE = "en-US-AndrewMultilingualNeural"
RATE = "+5%"
PITCH = "-2Hz"


def _find_ffmpeg() -> Path:
    matches = list((ROOT / "demo_video" / "node_modules" / "@remotion").rglob("ffmpeg.exe"))
    if not matches:
        raise FileNotFoundError("Could not locate Remotion bundled ffmpeg.exe inside demo_video/node_modules/@remotion")
    return matches[0]


@dataclass(frozen=True)
class VoiceBeat:
    name: str
    start_frame: int
    max_seconds: float
    text: str


INTRO_BEATS = [
    VoiceBeat(
        "intro_b1",
        start_frame=4,
        max_seconds=5.3,
        text="At unlit Indian crossings, two-wheelers and pedestrians share pitch-dark lanes.",
    ),
    VoiceBeat(
        "intro_b2",
        start_frame=164,
        max_seconds=6.1,
        text="Blinding headlights hide pedestrians, while close-passes go unseen until crashes happen.",
    ),
    VoiceBeat(
        "intro_b3",
        start_frame=350,
        max_seconds=4.5,
        text="Two-thirds of deaths hit riders and pedestrians, eighteen to forty-five.",
    ),
    VoiceBeat(
        "intro_b4",
        start_frame=480,
        max_seconds=3.9,
        text="Meet V R U Pulse: proactive road safety AI.",
    ),
]

OUTRO_BEATS = [
    VoiceBeat(
        "outro_b1",
        start_frame=6,
        max_seconds=5.1,
        text="Safe Route Shield guides riders clear, while intersections add solar beacons,",
    ),
    VoiceBeat(
        "outro_b2",
        start_frame=162,
        max_seconds=5.4,
        text="raised crossings, and helmet drives, backed by real highway crash rates.",
    ),
    VoiceBeat(
        "outro_b3",
        start_frame=328,
        max_seconds=7.6,
        text="Our fine-tuned model reaches ninety-two to ninety-four percent accuracy, abstaining as Unknown in glare.",
    ),
    VoiceBeat(
        "outro_b4",
        start_frame=562,
        max_seconds=6.0,
        text="Built for commuters, traffic police, and Smart Cities across India.",
    ),
    VoiceBeat(
        "outro_b5",
        start_frame=735,
        max_seconds=5.2,
        text="V R U Pulse: zero new hardware, protecting riders early.",
    ),
]


async def _synthesize_raw_mp3(beat: VoiceBeat, raw_mp3: Path) -> None:
    comm = edge_tts.Communicate(beat.text, VOICE, rate=RATE, pitch=PITCH)
    await comm.save(str(raw_mp3))


def _fft_broadcast_eq(mono: np.ndarray, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Apply smooth studio vocal EQ in frequency domain: clean rumble, add chest warmth + crisp presence."""
    n = len(mono)
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    spec = np.fft.rfft(mono)
    gain_db = np.zeros_like(freqs)
    # High-pass below 80 Hz
    gain_db -= 18.0 / (1.0 + (freqs / 72.0) ** 4)
    # Warm chest resonance around 155 Hz (+2.4 dB)
    gain_db += 2.4 * np.exp(-0.5 * ((np.log2(np.maximum(freqs, 20.0) / 155.0)) / 0.55) ** 2)
    # Cut muddy nasal 360 Hz (-2.2 dB)
    gain_db -= 2.2 * np.exp(-0.5 * ((np.log2(np.maximum(freqs, 20.0) / 360.0)) / 0.45) ** 2)
    # Crisp conversational clarity around 3.2 kHz (+2.8 dB)
    gain_db += 2.8 * np.exp(-0.5 * ((np.log2(np.maximum(freqs, 20.0) / 3200.0)) / 0.65) ** 2)
    # Subtle studio air around 9.5 kHz (+1.4 dB)
    gain_db += 1.4 * np.exp(-0.5 * ((np.log2(np.maximum(freqs, 20.0) / 9500.0)) / 0.65) ** 2)
    gain_db[0] = -40.0
    linear = 10.0 ** (gain_db / 20.0)
    return np.fft.irfft(spec * linear, n=n)


def _soft_compress(sig: np.ndarray, threshold: float = 0.24, ratio: float = 2.6) -> np.ndarray:
    """Smooth envelope compressor + gentle soft limiter for even broadcast dialogue."""
    abs_s = np.abs(sig)
    win = int(0.018 * SAMPLE_RATE)
    kernel = np.ones(win) / win
    env = np.convolve(abs_s, kernel, mode="same") + 1e-6
    gain = np.where(env > threshold, (threshold + (env - threshold) / ratio) / env, 1.0)
    compressed = sig * gain
    peak = max(1e-6, np.max(np.abs(compressed)))
    return np.tanh((compressed / peak) * 1.15) * 0.86


def _master_voice_to_48k_wav(ffmpeg_exe: Path, raw_mp3: Path, out_wav: Path) -> float:
    """Decode raw TTS MP3 at 48kHz via FFmpeg, trim silence, apply studio EQ & compression, normalize."""
    decoded_wav = raw_mp3.with_suffix(".decoded.wav")
    cmd = [
        str(ffmpeg_exe),
        "-y",
        "-i",
        str(raw_mp3),
        "-af",
        "aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=8",
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(decoded_wav),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed decoding {raw_mp3.name}:\n{proc.stderr}")

    with wave.open(str(decoded_wav), "rb") as wf:
        raw_bytes = wf.readframes(wf.getnframes())
    mono = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float64) / 32768.0

    # Trim leading & trailing dead silence cleanly with 20ms pad
    active = np.where(np.abs(mono) > 0.008)[0]
    if len(active) > 0:
        pad_in = int(0.015 * SAMPLE_RATE)
        pad_out = int(0.045 * SAMPLE_RATE)
        i0 = max(0, int(active[0]) - pad_in)
        i1 = min(len(mono), int(active[-1]) + pad_out)
        mono = mono[i0:i1]

    eq = _fft_broadcast_eq(mono, SAMPLE_RATE)
    mastered = _soft_compress(eq)

    # Gentle edge fades to prevent clicks
    fi = min(len(mastered), int(0.012 * SAMPLE_RATE))
    fo = min(len(mastered), int(0.030 * SAMPLE_RATE))
    mastered[:fi] *= np.linspace(0.0, 1.0, fi)
    mastered[-fo:] *= np.linspace(1.0, 0.0, fo)

    # Very subtle micro stereo width (+1 sample micro-delay subtle room presence? Keep crisp center vocal!)
    _save_stereo_wav(out_wav, mastered, mastered)
    return len(mastered) / float(SAMPLE_RATE)


def _save_stereo_wav(path: Path, left: np.ndarray, right: np.ndarray) -> None:
    stereo = np.stack([left, right], axis=1)
    stereo = np.clip(stereo, -0.95, 0.95)
    pcm = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _build_ducking_envelope(n_samples: int, intervals: list[tuple[float, float]]) -> np.ndarray:
    """Smooth raised-cosine ducking curve: 1.0 during gaps -> 0.30 underneath narration."""
    env = np.ones(n_samples, dtype=np.float64)
    ramp = int(0.35 * SAMPLE_RATE)
    min_gain = 0.30
    for start_s, end_s in intervals:
        i0 = max(0, int((start_s - 0.15) * SAMPLE_RATE))
        i1 = min(n_samples, int((end_s + 0.12) * SAMPLE_RATE))
        if i1 <= i0:
            continue
        target = np.full(i1 - i0, min_gain)
        r_in = min(ramp, (i1 - i0) // 2)
        if r_in > 0:
            fade_in = 0.5 * (1.0 + np.cos(np.linspace(0, np.pi, r_in)))
            target[:r_in] = min_gain + (1.0 - min_gain) * fade_in
            fade_out = 0.5 * (1.0 - np.cos(np.linspace(0, np.pi, r_in)))
            target[-r_in:] = min_gain + (1.0 - min_gain) * fade_out
        env[i0:i1] = np.minimum(env[i0:i1], target)
    return env


def _add_pad_chord(buf_l: np.ndarray, buf_r: np.ndarray, t0: float, t1: float, freqs: list[float], amp: float) -> None:
    i0 = int(t0 * SAMPLE_RATE)
    i1 = min(len(buf_l), int(t1 * SAMPLE_RATE))
    n = i1 - i0
    if n <= 0:
        return
    t = np.arange(n) / SAMPLE_RATE
    fade = min(0.9, (t1 - t0) * 0.28)
    env = np.minimum(1.0, t / fade) * np.minimum(1.0, (t[-1] - t + 1e-4) / fade)
    sig_l = np.zeros(n)
    sig_r = np.zeros(n)
    for idx, f in enumerate(freqs):
        det = 1.0 + (0.0025 if idx % 2 == 0 else -0.0025)
        vib = 1.0 + 0.0012 * np.sin(2 * np.pi * 3.8 * t)
        wave_l = np.sin(2 * np.pi * f * vib * t) + 0.22 * np.sin(4 * np.pi * f * t) * 0.5
        wave_r = np.sin(2 * np.pi * f * det * vib * t + 0.35) + 0.22 * np.sin(4 * np.pi * f * det * t) * 0.5
        sig_l += wave_l
        sig_r += wave_r
    norm = amp / max(1, len(freqs))
    buf_l[i0:i1] += env * norm * sig_l
    buf_r[i0:i1] += env * norm * sig_r


def _add_sub_thump(buf_l: np.ndarray, buf_r: np.ndarray, t0: float, f_start: float = 95.0, f_end: float = 36.0, dur: float = 0.55, amp: float = 0.24) -> None:
    i0 = int(t0 * SAMPLE_RATE)
    n = int(dur * SAMPLE_RATE)
    if i0 < 0 or i0 + n >= len(buf_l):
        return
    t = np.arange(n) / SAMPLE_RATE
    freq = f_end + (f_start - f_end) * np.exp(-t * 14.0)
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    env = np.exp(-t * 6.0) * np.minimum(1.0, t / 0.006)
    sig = amp * env * np.sin(phase)
    buf_l[i0 : i0 + n] += sig
    buf_r[i0 : i0 + n] += sig


def _add_noise_whoosh(buf_l: np.ndarray, buf_r: np.ndarray, t0: float, dur: float, amp: float, pan_start: float = -0.6, pan_end: float = 0.6, seed: int = 42) -> None:
    """Organic filtered pink-noise cinematic whoosh / wipe transition."""
    i0 = int(t0 * SAMPLE_RATE)
    n = int(dur * SAMPLE_RATE)
    if i0 < 0 or i0 + n >= len(buf_l):
        return
    rng = np.random.default_rng(seed)
    white = rng.normal(0.0, 1.0, n)
    # 3-pass moving smoothing -> warm low-mid air noise without harsh hiss
    air = np.convolve(white, np.ones(28) / 28.0, mode="same")
    air = np.convolve(air, np.ones(16) / 16.0, mode="same")
    air /= max(1e-6, np.max(np.abs(air)))
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    env = (np.sin(np.pi * t) ** 1.5) * np.exp(-((t - 0.55) ** 2) / 0.14)
    pan = np.linspace(pan_start, pan_end, n)
    sig = amp * env * air
    buf_l[i0 : i0 + n] += sig * np.cos((pan + 1) * np.pi / 4)
    buf_r[i0 : i0 + n] += sig * np.sin((pan + 1) * np.pi / 4)


def _add_soft_tactile_tap(buf_l: np.ndarray, buf_r: np.ndarray, t0: float, freq: float, amp: float, pan: float = 0.0) -> None:
    """Muted glass/marimba tactile UI chime (soft onset, zero harsh square edges)."""
    i0 = int(t0 * SAMPLE_RATE)
    dur = 0.42
    n = int(dur * SAMPLE_RATE)
    if i0 < 0 or i0 + n >= len(buf_l):
        return
    t = np.arange(n) / SAMPLE_RATE
    env = np.exp(-t * 9.5) * np.minimum(1.0, t / 0.006)
    click_transient = np.exp(-t * 140.0) * np.sin(2 * np.pi * freq * 2.5 * t) * 0.25
    tone = env * (0.8 * np.sin(2 * np.pi * freq * t) + 0.2 * np.sin(2 * np.pi * freq * 1.5 * t))
    sig = amp * (tone + click_transient)
    gl = math.cos((pan + 1) * np.pi / 4)
    gr = math.sin((pan + 1) * np.pi / 4)
    buf_l[i0 : i0 + n] += sig * gl
    buf_r[i0 : i0 + n] += sig * gr


def build_intro_bed(out_path: Path, voice_intervals: list[tuple[float, float]]) -> None:
    dur = 20.0
    n = int(dur * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    music_l = np.zeros(n, dtype=np.float64)
    music_r = np.zeros(n, dtype=np.float64)
    sfx_l = np.zeros(n, dtype=np.float64)
    sfx_r = np.zeros(n, dtype=np.float64)

    # Warm dusk harmonic progression resolving cleanly at Hero lockup
    _add_pad_chord(music_l, music_r, 0.0, 5.8, [73.42, 146.83, 174.61, 220.00], 0.24)
    _add_pad_chord(music_l, music_r, 5.3, 11.8, [65.41, 130.81, 174.61, 220.00], 0.23)
    _add_pad_chord(music_l, music_r, 11.4, 16.4, [58.27, 116.54, 146.83, 220.00], 0.24)
    _add_pad_chord(music_l, music_r, 16.0, 20.0, [73.42, 146.83, 220.00, 293.66], 0.28)

    # Muted warm heartbeat thumps up to conflict freeze
    for beat_t in np.arange(0.6, 15.8, 2.0 / 3.0):
        _add_sub_thump(music_l, music_r, float(beat_t), f_start=72.0, f_end=42.0, dur=0.22, amp=0.09)

    # Apply true smooth sidechain ducking to music pad under voiceover
    duck = _build_ducking_envelope(n, voice_intervals)
    music_l *= duck
    music_r *= duck

    # Organic road wind / oncoming vehicle swoosh up to frame 240
    _add_noise_whoosh(sfx_l, sfx_r, 3.8, 4.1, 0.16, pan_start=-0.3, pan_end=0.45, seed=7)
    # Laser vision scan sweep + radar lock taps @ f=238..260
    _add_noise_whoosh(sfx_l, sfx_r, 238 / FPS, 0.95, 0.24, pan_start=-0.8, pan_end=0.8, seed=19)
    _add_soft_tactile_tap(sfx_l, sfx_r, 250 / FPS, 587.33, 0.14, pan=-0.35)
    _add_soft_tactile_tap(sfx_l, sfx_r, 258 / FPS, 698.46, 0.13, pan=0.35)
    # KPI evidence card pops (f=368, 384, 400)
    _add_soft_tactile_tap(sfx_l, sfx_r, 368 / FPS, 523.25, 0.12, pan=-0.45)
    _add_soft_tactile_tap(sfx_l, sfx_r, 384 / FPS, 587.33, 0.12, pan=0.0)
    _add_soft_tactile_tap(sfx_l, sfx_r, 400 / FPS, 659.25, 0.12, pan=0.45)
    # Hero reveal deep drop + crystalline fifth chime @ f=486
    _add_sub_thump(sfx_l, sfx_r, 486 / FPS, f_start=92.0, f_end=36.0, dur=0.85, amp=0.26)
    _add_soft_tactile_tap(sfx_l, sfx_r, 486 / FPS, 587.33, 0.15, pan=-0.2)
    _add_soft_tactile_tap(sfx_l, sfx_r, 490 / FPS, 880.00, 0.14, pan=0.2)

    out_l = music_l + sfx_l
    out_r = music_r + sfx_r
    fade_n = int(0.45 * SAMPLE_RATE)
    out_l[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    out_r[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    _save_stereo_wav(out_path, out_l, out_r)
    print(f"  [intro_bed_48k] wrote 20.00s sidechain-ducked 48kHz WAV -> {out_path.name}")


def build_outro_bed(out_path: Path, voice_intervals: list[tuple[float, float]]) -> None:
    dur = 30.0
    n = int(dur * SAMPLE_RATE)
    music_l = np.zeros(n, dtype=np.float64)
    music_r = np.zeros(n, dtype=np.float64)
    sfx_l = np.zeros(n, dtype=np.float64)
    sfx_r = np.zeros(n, dtype=np.float64)

    # Warm uplifting SaaS chord progression
    _add_pad_chord(music_l, music_r, 0.0, 1.5, [73.42, 146.83, 174.61, 220.00], 0.19)
    _add_pad_chord(music_l, music_r, 1.1, 11.2, [73.42, 146.83, 220.00, 293.66, 369.99], 0.25)
    _add_pad_chord(music_l, music_r, 10.6, 19.2, [98.00, 196.00, 246.94, 293.66, 369.99], 0.25)
    _add_pad_chord(music_l, music_r, 18.6, 25.0, [110.00, 220.00, 277.18, 329.63, 392.00], 0.25)
    _add_pad_chord(music_l, music_r, 24.5, 30.0, [73.42, 146.83, 220.00, 293.66, 369.99, 440.0], 0.28)

    duck = _build_ducking_envelope(n, voice_intervals)
    music_l *= duck
    music_r *= duck

    # Smooth Before->After split-wipe air whoosh @ f=35..130
    _add_noise_whoosh(sfx_l, sfx_r, 35 / FPS, 1.55, 0.24, pan_start=-0.85, pan_end=0.85, seed=31)
    # Intervention cards & helmet snap latch (f=90, 95, 105, 120)
    _add_soft_tactile_tap(sfx_l, sfx_r, 90 / FPS, 587.33, 0.12, pan=-0.5)
    _add_sub_thump(sfx_l, sfx_r, 95 / FPS, f_start=110.0, f_end=55.0, dur=0.18, amp=0.14)
    _add_soft_tactile_tap(sfx_l, sfx_r, 95 / FPS, 880.00, 0.14, pan=0.0)
    _add_soft_tactile_tap(sfx_l, sfx_r, 105 / FPS, 659.25, 0.12, pan=0.0)
    _add_soft_tactile_tap(sfx_l, sfx_r, 120 / FPS, 739.99, 0.12, pan=0.5)

    # Architecture transition whoosh & pops
    _add_noise_whoosh(sfx_l, sfx_r, 325 / FPS, 0.75, 0.15, pan_start=-0.5, pan_end=0.5, seed=52)
    for idx, f_idx in enumerate([335, 345, 355, 365]):
        _add_soft_tactile_tap(sfx_l, sfx_r, f_idx / FPS, 440.0 + idx * 72.0, 0.09, pan=-0.45 + idx * 0.3)
    _add_soft_tactile_tap(sfx_l, sfx_r, 375 / FPS, 587.33, 0.12, pan=-0.4)
    _add_soft_tactile_tap(sfx_l, sfx_r, 390 / FPS, 739.99, 0.12, pan=0.0)
    _add_soft_tactile_tap(sfx_l, sfx_r, 405 / FPS, 880.00, 0.12, pan=0.4)

    # Roadmap transition whoosh & taps
    _add_noise_whoosh(sfx_l, sfx_r, 565 / FPS, 0.7, 0.14, pan_start=0.5, pan_end=-0.5, seed=73)
    _add_soft_tactile_tap(sfx_l, sfx_r, 580 / FPS, 523.25, 0.11, pan=-0.45)
    _add_soft_tactile_tap(sfx_l, sfx_r, 594 / FPS, 659.25, 0.11, pan=0.0)
    _add_soft_tactile_tap(sfx_l, sfx_r, 608 / FPS, 783.99, 0.11, pan=0.45)

    # Finale end-card warm sub drop + chord lock @ f=750
    _add_sub_thump(sfx_l, sfx_r, 750 / FPS, f_start=90.0, f_end=36.0, dur=0.9, amp=0.25)
    _add_soft_tactile_tap(sfx_l, sfx_r, 750 / FPS, 587.33, 0.14, pan=-0.25)
    _add_soft_tactile_tap(sfx_l, sfx_r, 754 / FPS, 880.00, 0.13, pan=0.25)

    out_l = music_l + sfx_l
    out_r = music_r + sfx_r
    fade_n = int(0.8 * SAMPLE_RATE)
    out_l[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    out_r[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    _save_stereo_wav(out_path, out_l, out_r)
    print(f"  [outro_bed_48k] wrote 30.00s sidechain-ducked 48kHz WAV -> {out_path.name}")


async def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    TMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = _find_ffmpeg()
    print(f"Studio Audio Engine: {VOICE} (rate={RATE}, pitch={PITCH}) + FFmpeg 48kHz mastering")

    intro_intervals: list[tuple[float, float]] = []
    outro_intervals: list[tuple[float, float]] = []

    for beat in INTRO_BEATS + OUTRO_BEATS:
        raw_mp3 = TMP_AUDIO_DIR / f"{beat.name}_raw.mp3"
        out_wav = AUDIO_DIR / f"{beat.name}.wav"
        await _synthesize_raw_mp3(beat, raw_mp3)
        dur_s = _master_voice_to_48k_wav(ffmpeg_exe, raw_mp3, out_wav)
        start_s = beat.start_frame / FPS
        if beat.name.startswith("intro"):
            intro_intervals.append((start_s, start_s + dur_s))
        else:
            outro_intervals.append((start_s, start_s + dur_s))
        status = "OK" if dur_s <= beat.max_seconds else f"OVER by {dur_s - beat.max_seconds:.2f}s"
        print(
            f"  [{beat.name}] @f={beat.start_frame:3d} ({start_s:4.2f}s..{start_s+dur_s:5.2f}s) "
            f"dur={dur_s:4.2f}s / slot={beat.max_seconds:4.2f}s [{status}] -> {out_wav.name}"
        )
        if dur_s > beat.max_seconds:
            raise RuntimeError(f"Beat {beat.name} exceeded slot ({dur_s:.2f}s > {beat.max_seconds:.2f}s)")

    print("Synthesizing 48kHz sidechain-ducked SFX + synth beds...")
    build_intro_bed(AUDIO_DIR / "intro_bed_48k.wav", intro_intervals)
    build_outro_bed(AUDIO_DIR / "outro_bed_48k.wav", outro_intervals)
    # Remove legacy draft MP3s / intermediate decoded WAVs
    for legacy in list(AUDIO_DIR.glob("*.mp3")) + [
        AUDIO_DIR / "intro_bed_sfx.wav",
        AUDIO_DIR / "outro_bed_sfx.wav",
    ]:
        legacy.unlink(missing_ok=True)
    for tmp in TMP_AUDIO_DIR.glob("*"):
        tmp.unlink(missing_ok=True)
    print("Done! Studio 48kHz WAV assets ready in:", AUDIO_DIR)


if __name__ == "__main__":
    asyncio.run(main())
