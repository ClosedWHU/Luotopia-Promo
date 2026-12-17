#!/usr/bin/env python3
"""Score the silent cut using the bundled capture timings."""

from array import array
import json
from math import cos, exp, pi, sin, tau
from pathlib import Path
from random import Random
import subprocess
import tempfile
import wave

from render import BEAT, FIRST_BEAT, FINAL, ROOT, SCENES, WORK, ffmpeg, scene_timing


RATE = 44100


def score():
    _, duration = scene_timing()
    page = {s['name']: s['downbeat'] for s in SCENES[1:]}
    beat = BEAT

    def part(program, pan, volume):
        notes = []
        parts.append(dict(program=program, pan=pan, volume=volume, notes=notes))

        def play(start, pitch, length, velocity):
            notes.append(dict(start=start, end=start + length, pitch=pitch - 3, velocity=velocity))
        return play

    parts = []
    piano = part(0, -0.06, 0.85)
    keys = part(4, -0.32, 0.43)
    bass = part(33, 0, 0.57)
    guitar = part(24, 0.35, 0.54)
    strings = part(48, 0.12, 0.21)
    ostinato = part(4, -0.08, 0.34)
    drums = []

    # D major notation. Keep the upper A through Gmaj9, A6 and F#m7.
    # The first line stops on E, the reprise reaches B before resolving.
    hook = ((0, 69), (0.75, 74), (1, 76), (1.5, 78), (2.75, 76), (3.5, 73))
    answer = ((0, 71), (0.75, 74), (1, 76), (1.5, 81), (2.5, 78), (3, 76))
    reprise = ((0, 71), (0.75, 74), (1, 76), (1.5, 83), (2.5, 81), (3, 78))
    draw = page['dining'] + 6
    # The title rises from 0.48 to 1.20 s. Start on a single piano note,
    # unfold Gmaj9 under the lettering, then lead into the first bass hit.
    for pos, pitch, length, velocity in (
        (0, 69, 0.88, 78), (0.75, 74, 0.28, 69), (1, 76, 0.52, 77),
        (1.5, 78, 1.77, 88), (3, 76, 0.56, 74), (3.5, 73, 0.43, 66),
    ):
        piano(FIRST_BEAT + pos * beat, pitch, length * beat, velocity)
    for pos, pitch, velocity in ((0.5, 43, 61), (1, 50, 55), (1.5, 59, 53), (2, 66, 49)):
        keys(FIRST_BEAT + pos * beat, pitch, (3.6 - pos) * beat, velocity)
    for pos, pitch, velocity in ((2.5, 59, 55), (3, 62, 62), (3.5, 66, 68)):
        guitar(FIRST_BEAT + pos * beat, pitch, 0.68 * beat, velocity)

    # Absolute beat, bass, Rhodes voicing and piano line. A chord change
    # can land on a backbeat without resetting the drum pattern.
    bars = [
        (page['schedule'], 45, (57, 61, 66, 69), answer),
        (8, 42, (57, 61, 64, 69), hook),
        # Campus and classroom wipes land inside the phrase on beats 13 and 18.
        # Let the piano mark both cuts while chords change every four beats.
        (12, 47, (57, 62, 66, 73), reprise),
        (16, 45, (55, 61, 64, 71), answer[:3] + ((1.5, 79), (2, 81), (2.75, 79), (3.5, 73))),
        (20, 38, (57, 62, 66, 69), ((0, 74), (0.75, 76), (1, 78), (1.5, 81), (2.75, 78), (3.5, 74))),
        (page['ai'], 43, (59, 62, 66, 69), hook),
        (28, 45, (57, 61, 66, 69), answer),
        (32, 42, (57, 61, 64, 69), hook[:4] + ((2.75, 81), (3.5, 78))),
        (36, 47, (57, 62, 66, 73), reprise[:4] + ((2.5, 78), (3, 76), (3.5, 74))),
        (page['forum'], 43, (59, 62, 66, 69), hook),
        (44, 45, (57, 61, 66, 69), reprise),
        (page['tongchuang'], 42, (57, 61, 64, 69), hook + ((4, 71), (4.5, 73), (5, 76))),
        (page['dining'], 47, (57, 62, 66, 73), ((0, 78), (1, 81), (2, 83))),
        (draw - 3, 45, (55, 61, 64, 71), ((0, 81), (0.5, 78), (1, 81), (1.5, 83), (2, 85))),
        (draw, 43, (59, 62, 66, 69), ((0, 86),)),
        (page['end-card'], 38, (57, 62, 66, 69), hook[:4] + ((2.75, 76),)),
        (66, 38, (54, 57, 62, 64), ((0, 74),)),
    ]
    for i, (offset, root, chord, line) in enumerate(bars):
        start = FIRST_BEAT + offset * beat
        beats = bars[i + 1][0] - offset if i + 1 < len(bars) else 4
        groove = page['schedule'] <= offset < draw
        build = offset + beats == draw
        for j, (pos, pitch) in enumerate(line):
            until = line[j + 1][0] if j + 1 < len(line) else beats
            length = min(until - pos, 0.45 if build else 2.4)
            piano(start + pos * beat, pitch, length * beat * 0.92,
                  91 if pos in (0, 1.5) else 74 if pos == 0.75 else 82)
        for j, pitch in enumerate(chord):
            keys(start + j * 0.012, pitch, beat * min(beats - 0.5, 2.4), 61 + j * 3)
            if page['forum'] - 4 <= offset < draw - 3 or offset == draw:
                strings(start, pitch, beats * beat - 0.06, 55)
        bass(start, root, beat * (1.25 if groove else beats - 0.35), 83 if groove else 69)
        if groove:
            bass(start + 1.5 * beat, root + 12, beat * 0.36, 66)
            if beats >= 4:
                bass(start + 2.5 * beat, root + 7, beat * 0.65, 74)
                bass(start + (beats - 0.5) * beat, bars[i + 1][1] - 1, beat * 0.39, 60)
            if beats > 4:
                bass(start + 3.5 * beat, root, beat * (beats - 4.1), 73)
            for b in range(beats):
                t = start + b * beat
                drums.append((t, 'kick' if (offset + b) % 2 == 0 else 'rim', 1 if offset >= page['forum'] else 0.76))
                if not build:
                    drums.append((t + beat * 0.52, 'hat', 0.55 if b % 2 else 0.8))
        if offset == draw:
            drums.append((start, 'kick', 1.15))
            for j, pitch in enumerate(chord):
                guitar(start + 0.016 * j, pitch, 0.85, 84)

        # Let the chord carry the downbeat. Pick up its inner voices on the
        # following eighth and release the final note before the next chord.
        if groove and not build:
            pattern = (2, 1, 3, 1, 2, 0, 1, 3)
            for step in range(1, 2 * beats):
                pitch = chord[pattern[(step - 1) % len(pattern)]]
                length = 0.40 if step == 2 * beats - 1 else 0.62
                ostinato(start + step * beat / 2, pitch, length * beat, 59)
    return parts, drums, round(duration * RATE)


def percussion(samples, drums):
    rng = Random(49)
    for time, sound, gain in drums:
        first = round(time * RATE)
        slow = fast = 0.0
        for n in range(round(RATE * 0.24)):
            t = n / RATE
            noise = rng.uniform(-1, 1)
            fast += 0.38 * (noise - fast)
            slow += 0.08 * (noise - slow)
            if sound == 'kick':
                value = 0.14 * sin(tau * (56*t + 1.65*(1-exp(-52*t)))) * exp(-19*t)
            elif sound == 'rim':
                value = (0.031 * (fast - slow) + 0.038*sin(tau*480*t)*exp(-80*t)) * exp(-38*t)
            else:
                value = 0.013 * (noise - fast) * exp(-70*t)
            value *= min(1, t / 0.002, (0.24 - t) / 0.01)
            index = 2 * (first + n)
            samples[index] += value * gain
            samples[index + 1] += value * gain


def make_score(path):
    parts, drums, count = score()
    with tempfile.TemporaryDirectory(dir=WORK) as directory:
        data = Path(directory) / 'score.json'
        raw = Path(directory) / 'ensemble.f32'
        data.write_text(json.dumps(dict(rate=RATE, frames=count, parts=parts)))
        subprocess.run(['swift', str(ROOT / 'render_ensemble.swift'), str(data), str(raw)], check=True)
        samples = array('f')
        with raw.open('rb') as stream:
            samples.fromfile(stream, count * 2)
    percussion(samples, drums)
    gain = 0.78 * 32767 / max(map(abs, samples))
    pcm = array('h')
    for i in range(count):
        fade = 0.5 - 0.5 * cos(pi * min(1, (count - i - 1) / (0.8 * RATE)))
        pcm.extend((round(samples[2*i] * gain * fade), round(samples[2*i+1] * gain * fade)))
    with wave.open(str(path), 'wb') as stream:
        stream.setparams((2, 2, RATE, count, 'NONE', 'not compressed'))
        stream.writeframes(pcm.tobytes())


if __name__ == '__main__':
    WORK.mkdir(parents=True, exist_ok=True)
    music = WORK / 'luotopia-instrumental.wav'
    make_score(music)
    staged = WORK / 'luotopia-day-one-music.mp4'
    ffmpeg('-i', str(FINAL / 'luotopia-day-one.mp4'), '-i', str(music),
           '-map', '0:v:0', '-map', '1:a:0', '-af', 'highpass=f=32:p=2,apad',
           '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest',
           '-movflags', '+faststart', str(staged))
    staged.replace(FINAL / staged.name)
