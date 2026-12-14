#!/usr/bin/env python3
"""Mix the latest silent cut with the locally synthesized instrumental."""

from array import array
import json
from math import cos, exp, pi, sin, sqrt, tau
from random import Random
import subprocess
import tempfile
import wave

from pathlib import Path

from render import FINAL, ROOT, SCENES, WORK, ffmpeg, scene_timing


RATE = 44100
TRANSPOSE = -3
PIANO = ((1, 1.0, 2.0), (2, 0.28, 3.7), (3, 0.12, 5.6), (4, 0.055, 7.6), (6, 0.026, 12.0))
LEAD_PIANO = ((1, 0.92, 3.1), (2, 0.35, 5.1), (3, 0.15, 8.4), (4, 0.095, 11.0), (6, 0.038, 15.0))
PIZZICATO = ((1, 0.58, 15.0), (2, 0.38, 18.0), (3, 0.16, 24.0), (4, 0.05, 30.0))
HARP = ((1, 0.90, 3.1), (2, 0.19, 5.6), (3, 0.15, 8.0), (5, 0.045, 13.0))
FLOWING_HARP = ((1, 0.73, 2.9), (2, 0.24, 5.9), (3, 0.13, 8.6), (5, 0.047, 14.0))


def add_note(left, right, time, midi, duration, gain, pan, partials):
    first = round(time * RATE)
    count = min(round(duration * RATE), len(left) - first)
    midi += TRANSPOSE
    frequency = 440 * 2 ** ((midi - 69) / 12)
    left_gain = gain * sqrt(0.5 * (1 - pan))
    right_gain = gain * sqrt(0.5 * (1 + pan))
    for harmonic, amplitude, decay in partials:
        step = tau * frequency * harmonic * sqrt(1 + 0.00018 * harmonic**2) / RATE
        if harmonic == 1 and midi < 62:
            amplitude *= 0.48
        for sample in range(count):
            elapsed = sample / RATE
            edge = min(1.0, elapsed / 0.012, (duration - elapsed) / 0.090)
            value = amplitude * edge * exp(-decay * elapsed) * sin(step * sample)
            left[first + sample] += value * left_gain
            right[first + sample] += value * right_gain


def add_brush_tap(left, right, time, gain, rng):
    first = round(time * RATE)
    fast = slow = 0.0
    for sample in range(min(round(0.09 * RATE), len(left) - first)):
        elapsed = sample / RATE
        noise = rng.uniform(-1, 1)
        fast += 0.28 * (noise - fast)
        slow += 0.07 * (noise - slow)
        envelope = min(1, elapsed / 0.010) * exp(-43 * elapsed)
        value = (fast - slow) * envelope * gain
        left[first + sample] += 0.81 * value
        right[first + sample] += value


def ensemble_part(program, pan, volume, notes):
    # Carry common tones across bar lines with a single articulation.
    phrases = []
    for start, end, pitch in notes:
        if phrases and pitch == phrases[-1][2] and abs(start - phrases[-1][1]) < 0.001:
            phrases[-1] = (phrases[-1][0], end, pitch)
        else:
            phrases.append((start, end, pitch))

    return dict(program=program, pan=pan, volume=volume, notes=[
        dict(start=start, end=end, pitch=pitch + TRANSPOSE) for start, end, pitch in phrases
    ])


def mix_ensemble(left, right, parts):
    with tempfile.TemporaryDirectory(dir=WORK) as directory:
        score = Path(directory) / "ensemble.json"
        raw = Path(directory) / "ensemble.f32"
        score.write_text(json.dumps(dict(rate=RATE, frames=len(left), parts=parts)), encoding="utf-8")
        subprocess.run(["swift", str(ROOT / "render_ensemble.swift"), str(score), str(raw)], check=True)
        samples = array("f")
        with raw.open("rb") as stream:
            samples.fromfile(stream, len(left) * 2)
    for index in range(len(left)):
        left[index] += samples[2 * index]
        right[index] += samples[2 * index + 1]


def motif(first, second, third, fourth):
    return ((0.75, first), (0.75, second), (1, third), (1.5, fourth))


def answer(first, second, third, fourth):
    return ((0.5, None), (1, first), (0.5, second), (1.5, third), (0.5, fourth))


def sustained_phrase(first, second, third):
    return ((1.5, first), (0.5, second), (2, third))


def pickup(first, second, third, fourth):
    return ((1.5, first), (0.5, None), (0.5, second), (0.5, third), (1, fourth))


def add_flowing_harp(left, right, start, beats, pitches, voicing, gain):
    # Let the next string ring before damping the previous one. The overlap
    # comes from the note envelopes, with no delay repeats or sustained pad.
    patterns = ((0, 1, 2, 1, 0, 2, 1, 2), (1, 0, 2, 1, 2, 0, 1, 2))
    for eighth, degree in enumerate(patterns[voicing % len(patterns)]):
        accent = 1.0 if eighth in (0, 4) else 0.69 + 0.07 * (eighth % 3)
        add_note(left, right, start + eighth * beats / 2, pitches[degree], 1.18,
                 gain * accent, -0.22, FLOWING_HARP)


def make_score(path):
    offsets, duration = scene_timing()
    starts = {scene["name"]: start for scene, start in zip(SCENES, offsets)}
    count = round(duration * RATE)
    left = array("f", [0.0]) * count
    right = array("f", [0.0]) * count
    percussion_rng = Random(49)

    # The result animation starts about 3.5 seconds into the dining scene.
    draw_result = starts["dining"] + 3.5
    # Fifteen bars share one tempo. The scene changes fall near bar lines,
    # while the cadence is timed to the result animation itself.
    bar = draw_result / 15

    # Each bar gives the bass pitch, inner and upper harmony, melody and texture.
    sections = (
        (0.0, bar, (
            (None, 57, None, ((1, None), (0.75, 74), (0.75, 78), (1, 76), (0.5, 69)), "opening"),  # D
        )),
        (bar, bar * 6, (
            # Let the title phrase ring through the cut. The two-note answer
            # enters around the tap that advances the timetable to next week.
            (50, 57, 66, ((2.5, None), (0.75, 78), (0.75, 74)), "sparse"),  # D
            (49, 57, 64, answer(76, 73, 76, 74), "sparse"),   # A/C♯
            (47, 62, 67, sustained_phrase(74, 76, 71), "sparse"),  # G6/B
            (50, 59, 67, motif(74, 79, 78, 71), "pulse"),      # G/D
            (54, 57, 62, answer(81, 78, 76, 69), "pulse"),     # D(add9)/F♯
        )),
        (bar * 6, bar * 10, (
            (55, 59, 62, ((1.5, 62), (2.5, 66)), "quiet"),  # Gmaj7
            (54, 57, 62, ((2.5, 64), (1.5, 69)), "quiet"),  # D(add9)/F♯
            (52, 60, 67, ((1.5, 67), (2.5, 72)), "quiet"),    # C/E
            (50, 60, 66, ((2.5, 69), (1.5, 66)), "quiet"),    # D7
        )),
        (bar * 10, bar * 13, (
            (43, 59, 62, motif(74, 79, 78, 71), "flute"),  # Gmaj7
            (48, 64, 67, answer(76, 72, 79, 76), "flute"),  # C
            (52, 59, 67, sustained_phrase(76, 79, 83), "pulse"),  # Em7
        )),
        (bar * 13, draw_result, (
            (50, 59, 67, motif(79, 83, 81, 74), "lift"),    # G/D
            (45, 61, 67, pickup(81, 85, 83, 88), "lift"),   # A7 with pickup
        )),
        (draw_result, starts["end-card"], (
            (50, 62, 69, ((4, 86),), "tutti"),  # D
        )),
        (starts["end-card"], duration, (
            (50, 62, 69, motif(74, 78, 76, 69), "coda"),  # D(add9)
            (50, 62, None, ((1.5, 74), (2.5, None)), "coda"),  # D
        )),
    )
    melody_gain = {"opening": 0.18, "sparse": 0.22, "quiet": 0.16,
                   "pulse": 0.25, "lift": 0.25, "tutti": 0.25, "coda": 0.17}
    flute = []
    for begin, end, bars in sections:
        beats = (end - begin) / (4 * len(bars))
        for index, (bass, inner, upper, melody, articulation) in enumerate(bars):
            start = begin + 4 * index * beats
            stop = min(start + 4 * beats, duration - 0.55)
            if articulation == "opening":
                add_note(left, right, start + 0.6 * beats, inner + 12, 0.68, 0.049, 0.14, HARP)
            position = start
            for length, pitch in melody:
                next_position = position + length * beats
                if pitch is not None:
                    if articulation == "flute":
                        flute.append((position, next_position, pitch))
                    else:
                        strike = LEAD_PIANO if articulation in ("pulse", "lift", "tutti") else PIANO
                        lead_duration = min(1.9, length * beats + 0.23)
                        add_note(left, right, position, pitch, lead_duration, melody_gain[articulation], -0.04, strike)
                position = next_position

            if articulation in ("sparse", "quiet", "flute", "pulse", "lift"):
                pluck = bass + 12
                if pluck + TRANSPOSE < 60:
                    pluck += 12
                add_note(left, right, start, pluck, 0.26, 0.085, 0.30, PIZZICATO)
                harp_voicing = sorted((bass + 24, inner + 12, upper + (12 if upper < 67 else 0)))
                harp_gain = 0.048 if articulation == "quiet" else 0.058
                add_flowing_harp(left, right, start, beats, harp_voicing, index, harp_gain)
            if articulation == "quiet":
                add_note(left, right, start + 3 * beats, pluck, 0.24, 0.060, 0.30, PIZZICATO)
            if articulation in ("pulse", "lift"):
                add_brush_tap(left, right, start, 0.24, percussion_rng)
                add_brush_tap(left, right, start + 2.5 * beats, 0.12, percussion_rng)
            if articulation == "lift":
                add_note(left, right, start + 3.25 * beats, upper + 24, 0.72, 0.067, -0.27, HARP)
                add_brush_tap(left, right, start + 2 * beats, 0.20, percussion_rng)
            if articulation == "tutti":
                flute.append((start, stop, 86))
                for offset, (pitch, gain) in enumerate(((66, 0.055), (69, 0.065), (74, 0.08))):
                    add_note(left, right, start + 0.012 * offset, pitch, 1.40, gain, -0.04, LEAD_PIANO)
                for offset, pitch in enumerate((62, 69, 74, 78, 81)):
                    add_note(left, right, start + offset * 0.022, pitch, 1.30, 0.080, -0.23, HARP)
                add_brush_tap(left, right, start, 0.20, percussion_rng)
            if articulation == "coda" and index == 0:
                add_note(left, right, start, 62, 2.75, 0.088, -0.16, PIANO)
                for beat, pitch in ((0.0, 69), (0.75, 74), (1.5, 78), (2.75, 81)):
                    add_note(left, right, start + beat * beats, pitch, 1.42, 0.041, -0.22, FLOWING_HARP)

    mix_ensemble(left, right, (ensemble_part(73, 0.23, 0.56, flute),))

    peak = max(max(map(abs, left)), max(map(abs, right)))
    # Cap peaks without turning up the rest of the mix when a cue is softened.
    master_gain = 0.55 / max(0.55, peak)
    samples = array("h")
    tail = round(0.65 * RATE)
    for index in range(count):
        fade = 0.5 - 0.5 * cos(pi * min(1.0, (count - index - 1) / tail))
        scale = master_gain * fade * 32767
        samples.extend((round(left[index] * scale), round(right[index] * scale)))
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(2)
        stream.setsampwidth(2)
        stream.setframerate(RATE)
        stream.writeframes(samples.tobytes())


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    music = WORK / "luotopia-instrumental.wav"
    make_score(music)
    staged = WORK / "luotopia-day-one-music.mp4"
    ffmpeg(
        "-i", str(FINAL / "luotopia-day-one.mp4"), "-i", str(music),
        "-map", "0:v:0", "-map", "1:a:0", "-af", "highpass=f=145:p=2,apad",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", str(staged),
    )
    staged.replace(FINAL / staged.name)
