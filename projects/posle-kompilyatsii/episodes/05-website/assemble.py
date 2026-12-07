"""Assemble the vertical episode around the laptop's continuous screen state."""
import argparse
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy.signal import butter, sosfilt
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "03-ok"))
from render import caption, decode, font, homography, screen_quad

FPS, RATE, SIZE = 60, 24000, (1080, 1920)
BLOCK = RATE // FPS
CAPTIONS = [
    ("Астра, давай сделаем сайт.", "Мне надо продать один стул."),
    ("Фото, цена и кнопка «Забрать».",),
    ("Погоди. А личный кабинет?", "Чтобы человек видел все свои стулья."),
    ("У него будет один. Твой.",),
    ("Тогда подписка!", "Каждый месяц новый стул."),
    ("А остальные стулья где?",),
    ("Это второй этап.",),
    ("Я пока выложила первый.",),
    ("Подожди. Кто-то уже нажал «Забрать»?",),
    ("Миша. Будет через десять минут.",),
    ("Круто. А приложение сделаем?",),
    ("Сначала найди второй стул.",),
]
# Fractions refer to the full spoken passage including its reaction hold.
COVERAGE = [
    ((0, "4324c3a1", 2.5, None), (.49, "8882a444", .77, "opening")),
    ((0, "dbafb68a", .22, "proposal"),),
    ((0, "89e9cd00", .16, None), (.48, "dbafb68a", .54, "account")),
    ((0, "5ef09e44", .25, None), (.75, "451969e0", .77, None)),
    ((0, "4324c3a1", 4.65, None), (.45, "dbafb68a", .23, "subscription")),
    ((0, "5ef09e44", 1.65, None),),
    ((0, "381ab328", .43, None),),
    ((0, "83400e60", .65, None), (.28, "dbafb68a", .56, "live")),
    ((0, "dbafb68a", .25, "reserved"), (.58, "89e9cd00", 1.86, None)),
    ((0, "dbafb68a", .60, "reserved"), (.64, "5ef09e44", 2.15, None)),
    ((0, "4324c3a1", 6.6, None),),
    ((0, "5ef09e44", 2.68, None), (.57, "451969e0", 1.42, None)),
]
UI_SIZE = (1000, 620)
# Push-in on the prop is shown before the listing is built. Keep the unlit
# computer secondary, at the edge of this detail shot.
CHAIR_CROP = (485, 1315, 1070, 1870)


def default_library():
    project_library = HERE.parents[1] / "library"
    if project_library.is_dir():
        return project_library
    return Path(os.environ["TEMP"]) / "astra-library60/repo/projects/posle-kompilyatsii/library"


def take(index, hold, episode, pause_trims):
    samples, rate = sf.read(episode / "audio" / f"{index:02}.wav")
    if samples.ndim != 1 or rate != RATE or not np.isfinite(samples).all():
        raise ValueError(f"Invalid dialogue format for line {index}")
    levels = np.sqrt(np.mean(samples[: len(samples) // 240 * 240].reshape(-1, 240) ** 2, axis=1))
    voice = np.flatnonzero(levels > max(.004, np.quantile(levels, .93) * .045))
    if not len(voice):
        raise ValueError(f"Empty dialogue for line {index}")
    start = max(0, voice[0] * 240 - round(.07 * RATE))
    end = min(len(samples), (voice[-1] + 1) * 240 + round(.075 * RATE))
    samples = samples[start:end].copy()
    for left, right in reversed(pause_trims):
        a = round(left * RATE) - start
        b = round(right * RATE) - start
        if not 0 < a < b < len(samples):
            raise ValueError(f"Pause trim outside take {index}")
        samples = np.concatenate((samples[:a], samples[b:]))
    fade = np.linspace(0, 1, 120)
    samples[:120] *= fade
    samples[-120:] *= fade[::-1]
    signal = samples[np.abs(samples) > .010]
    samples = np.tanh(samples * min(4, .115 / np.sqrt(np.mean(signal ** 2))))
    speech = len(samples) / RATE
    frames = math.ceil((speech + hold) * FPS)
    return np.pad(samples, (0, frames * BLOCK - len(samples))), speech


def chair_photo(source):
    image = next(decode(source, 2.8, 1, False))
    return image.crop(CHAIR_CROP)


def make_screen(state, chair):
    web = state in ("live", "reserved")
    paper = Image.new("RGBA", UI_SIZE, "#eae4d7" if web else "#18242b")
    draw = ImageDraw.Draw(paper)
    draw.rectangle((0, 0, 1000, 67), fill="#26353a")
    for x, color in [(26, "#bb7d72"), (46, "#dbab74"), (66, "#9abb99")]:
        draw.ellipse((x, 29, x + 8, 37), fill=color)
    draw.rounded_rectangle((145, 12, 861, 54), 13, fill="#162129", outline="#435151", width=2)
    draw.text((172, 16), "odin-stul.example" if web else "Чат с Астрой · Новый сайт",
              font=font(27, False), fill="#e1e9dd")
    if web:
        photo = ImageOps.fit(chair, (342, 408), method=Image.Resampling.LANCZOS)
        mask = Image.new("L", photo.size)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 341, 407), 23, fill=255)
        paper.paste(photo, (43, 122), mask)
        draw.text((429, 126), "СТУЛ С ОБИВКОЙ", font=font(42), fill="#282d29")
        draw.text((428, 199), "1 500 ₽", font=font(79), fill="#242c27")
        draw.text((436, 321), "Самовывоз сегодня", font=font(38, False), fill="#4a554c")
        draw.rounded_rectangle((426, 409, 955, 524), 27,
                               fill="#425147" if state == "reserved" else "#27554b")
        draw.text((690, 457), "Миша забронировал" if state == "reserved" else "Забрать",
                  font=font(46 if state == "reserved" else 60), anchor="mm", fill="#fbf4e3")
        return paper

    text = {
        "proposal": (("Продай мой стул",), ("Фото, цена и кнопка", "«Забрать»")),
        "account": (("Нужен личный кабинет",), ("У нас один стул.",)),
        "subscription": (("Добавь подписку", "на стулья"), ("Новый стул каждый месяц",)),
    }[state]
    for index, lines in enumerate(text):
        y = 110 if index == 0 else 319
        x = 138 if index == 0 else 40
        draw.rounded_rectangle((x, y, x + 820, y + 157), 24, fill="#355751" if index == 0 else "#273940")
        for line_index, line in enumerate(lines):
            draw.text((x + 25, y + 39 + line_index * 55 if len(lines) == 1 else y + 18 + line_index * 55),
                      line, font=font(53), fill="#fbf2df")
    draw.rounded_rectangle((41, 525, 959, 589), 20, outline="#4d6565", width=3)
    draw.text((67, 535), "Сообщение Астре", font=font(34, False), fill="#a5b8b2")
    return paper


@lru_cache(maxsize=32)
def overlay(screen_state, position):
    zoom, left, top = 1.40, 116, 333
    bounds = (92, 648, 930, 1305)
    dest = (screen_quad(position) - (left, top)) * zoom - bounds[:2]
    coord = homography(dest, [(0, 0), (1000, 0), (1000, 620), (0, 620)])
    layer = SCREENS[screen_state].transform((bounds[2]-bounds[0], bounds[3]-bounds[1]),
                                             Image.Transform.PERSPECTIVE, coord,
                                             Image.Resampling.BICUBIC)
    return (left, top, left + SIZE[0] / zoom, top + SIZE[1] / zoom), bounds[:2], layer


@lru_cache(maxsize=2)
def hook(title):
    image = Image.new("RGBA", (780, 112))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, 779, 111), 26, fill=(19, 26, 24, 230))
    size = 56
    while font(size).getlength(title) > 708:
        size -= 1
    draw.text((390, 52), title, anchor="mm", font=font(size), fill="#f3e5cd")
    return image


def soundtrack(takes, starts, live, reserve):
    voice = np.concatenate([audio for audio, _ in takes])
    rng = np.random.default_rng(16)
    room = sosfilt(butter(2, [100, 780], btype="bandpass", fs=RATE, output="sos"),
                  rng.normal(0, .00145, len(voice)))
    reflection = np.pad(voice, (568, 0))[:len(voice)] * .038
    mix = np.stack((voice + room + reflection, voice + room + reflection), axis=1)

    def pluck(frame, gain, note, pan=.0, decay=15):
        start = frame * BLOCK
        seconds = np.arange(min(round(.39 * RATE), len(voice) - start)) / RATE
        phase = seconds * (440 * 2 ** ((note - 69) / 12)) * 2 * np.pi
        source = (np.sin(phase) + .28 * np.sin(2 * phase + .6) * np.exp(-18 * seconds))
        envelope = np.minimum(1, seconds * 320) * np.exp(-decay * seconds)
        envelope *= np.clip((.39 - seconds) / .025, 0, 1)
        mix[start:start + len(seconds)] += (gain * source * envelope)[:, None] * [1-pan, 1+pan]

    # A short recurring pizzicato motif follows the host's escalating plans.
    for frame, spacing, gain, notes in [
        (4, 17, .013, (62, 65, 69)),
        (starts[2] + 30, 13, .024, (62, 65, 69)),
        (starts[4] + 8, 10, .029, (65, 69, 74)),
        (starts[6] + 1, 14, .020, (69, 65, 62)),
    ]:
        for index, note in enumerate(notes):
            pluck(frame + spacing * index, gain, note, (-.22, .16, -.09)[index])

    # Buttons change state on these frames. The original source audio is muted.
    length = round(.07 * RATE)
    t = np.arange(length) / RATE
    click = sosfilt(butter(2, [650, 3100], btype="bandpass", fs=RATE, output="sos"),
                    rng.normal(0, 1, len(t)))
    start = live * BLOCK
    mix[start:start+length] += (.094 * click * np.minimum(1, t * 850) * np.exp(-t * 95))[:, None]
    pluck(reserve, .032, 76, .12, 18)
    pluck(reserve + 6, .022, 81, .10, 21)
    return mix


def render(library, output, *, episode=HERE, coverage=COVERAGE, captions=CAPTIONS,
           screens=None, click_state="live", click_offset=0, status_state="reserved",
           title="Один стул. Целый стартап.", pause_trims=None):
    global SCREENS
    cues = json.loads((episode / "dialogue.json").read_text(encoding="utf-8"))
    if not len(cues) == len(coverage) == len(captions):
        raise ValueError("Dialogue, coverage and captions must describe the same cues.")
    pool = library / "60fps"

    @lru_cache(maxsize=None)
    def asset(key):
        paths = list(pool.glob(f"flow-*/**/*{key}*.mp4"))
        if len(paths) != 1:
            raise FileNotFoundError(f"{key}: {paths}")
        return paths[0]

    @lru_cache(maxsize=None)
    def available(key):
        count = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                 "-show_entries", "stream=nb_frames",
                                 "-of", "csv=p=0", str(asset(key))])
        return int(count)

    if screens is None:
        chair = chair_photo(asset("8882a444"))
        screens = {state: make_screen(state, chair) for state in
                   ("proposal", "account", "subscription", "live", "reserved")}
    SCREENS = screens
    overlay.cache_clear()
    if pause_trims is None:
        pause_trims = {3: ((1.05, 1.20), (2.31, 2.88))} if episode == HERE else {}
    takes = [take(i, cue[3], episode, pause_trims.get(i, ())) for i, cue in enumerate(cues)]
    starts = np.cumsum([0] + [len(audio) // BLOCK for audio, _ in takes]).tolist()
    shots = []
    for cue, sequence in enumerate(coverage):
        count = starts[cue+1] - starts[cue]
        for index, (portion, key, source, state) in enumerate(sequence):
            start = starts[cue] + round(portion * count)
            end = (starts[cue] + round(sequence[index+1][0] * count)
                   if index + 1 < len(sequence) else starts[cue+1])
            if end - start >= available(key):
                raise ValueError(f"Shot {key} cannot cover frames {start} through {end}")
            source = min(round(source * FPS), available(key) - (end - start) - 1) / FPS
            shots.append((cue, start, end, key, source, state))
    live = next(start for _, start, _, _, _, state in shots if state == click_state)
    live += round(click_offset * FPS)
    reserve = next(start for _, start, _, _, _, state in shots if state == status_state)
    print("Cues:", [(round(starts[i]/FPS, 2), round(take[1], 2)) for i, take in enumerate(takes)],
          "Total:", starts[-1]/FPS, flush=True)
    metadata = dict(fps=FPS, frames=starts[-1], cues=starts[:-1], click=live, status=reserve,
                    shots=[dict(cue=c, start=a, end=b, asset=k, source_in=s, screen=m)
                           for c, a, b, k, s, m in shots])
    (episode / "montage.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    with tempfile.TemporaryDirectory() as work:
        wav = Path(work) / "mix.wav"
        sf.write(wav, soundtrack(takes, starts, live, reserve), RATE, subtype="PCM_24")
        program = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", "1080x1920", "-r", "60", "-i", "-", "-i", str(wav),
                   "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                   "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                   "-c:v", "libx264", "-preset", "veryfast", "-threads", "6", "-crf", "17",
                   "-maxrate", "9200k", "-bufsize", "14000k", "-g", "120",
                   "-af", "loudnorm=I=-16:LRA=8:TP=-1.5", "-c:a", "aac",
                   "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(output)]
        encoder = sp.Popen(program, stdin=sp.PIPE)
        try:
            for cue, start, end, key, source, state in shots:
                speech = takes[cue][1]
                chunks = captions[cue]
                if " ".join(chunks) != cues[cue][1]:
                    raise ValueError(f"Caption differs from cue {cue}")
                astra = cues[cue][0] == "gpt"
                for index, shot in enumerate(decode(asset(key), source, end-start, False)):
                    frame = start + index
                    if state == "opening":
                        shot = shot.resize(SIZE, Image.Resampling.LANCZOS, box=(470, 878, 1055, 1918))
                    elif state:
                        crop, xy, layer = overlay(state, round((source + index/FPS) * 3) / 3)
                        shot = shot.resize(SIZE, Image.Resampling.BILINEAR, box=crop)
                        shot.paste(layer, xy, layer)
                    if frame < round(1.67 * FPS):
                        shot.paste(hook(title), (126, 238), hook(title))
                    elapsed = (frame - starts[cue]) / FPS
                    if elapsed < speech + .13:
                        ratio = len(chunks[0]) / (len(cues[cue][1]) - 1)
                        part = chunks[-1] if elapsed >= speech * ratio else chunks[0]
                        layer = caption(part, astra)
                        shot.paste(layer, ((SIZE[0]-layer.width)//2, 1460), layer)
                    encoder.stdin.write(shot.tobytes())
                print(round(end/FPS, 2), key, state or "", flush=True)
        finally:
            encoder.stdin.close()
            status = encoder.wait()
        if status:
            raise RuntimeError(f"FFmpeg encoding failed with status {status}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, default=default_library())
    parser.add_argument("--output", type=Path, default=HERE / "reel-05-website.mp4")
    args = parser.parse_args()
    render(args.library, args.output)
