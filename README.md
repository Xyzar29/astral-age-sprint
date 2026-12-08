# Astral Age Sprint — The Traveller of the Seventh Sigil

[![Astral Age Sprint](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/xyzar29/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/xyzar29/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

> **Note:** this repository has not been created on GitHub yet. The
> `xyzar29` and `astral-age-sprint` placeholders in the rank and reward badge URLs
> above must be replaced with the real repository owner and name when the
> repository is created. The first badge (the competition badge) is live
> as written.

A 60-second vertical pilot for an 80s New Age space-magic fantasy series,
made entirely by the program in this repository. A hooded traveller crosses
a nebula world of chrome geometry and glowing sigils, following the signs
to a sky mandala — and is remembered in the last shot, facing the viewer
for the first time, haloed by the sigil, under the same ringed planet that
opened the film.

## The video

- `video.mp4` — 720×1280 vertical, 60 seconds, H.264 video + AAC audio.
- Eight shots of 7.5 seconds each, one continuous journey:
  1. The traveller under the ringed planet (opening on the traveller).
  2. Twin moons, floating chrome pyramids, a shooting star.
  3. Close-up: glowing eyes and a brow sigil in the hood's shadow.
  4. A field of chrome monoliths marked with sigils.
  5. The portal ring — the traveller reaches for it.
  6. A crystal crossing over a bridge of light.
  7. Kneeling before the great sky mandala.
  8. The traveller remembered — same world as the opening, now facing us.
- `keyframes.jpg` — the sheet of 8 stills at equal spacing, made from
  `video.mp4` with the kit's exact ffmpeg commands (1004×886).

## Everything is original and generated

No borrowed footage, art, music, logos, people or characters. The visuals
are drawn procedurally (nebula gradients, star fields, chrome geometry,
sigils, the traveller) and the soundtrack is synthesized (slow chord pads,
a pentatonic bell arpeggio, shimmer and wind) — all by `render.py`.

## Files

- `render.py` — the program that made the video. Run it to regenerate
  `video.mp4` from scratch (needs Python 3 with Pillow and NumPy, plus
  ffmpeg on PATH; about 90 seconds on this machine).
- `main.py` — the entrypoint make.fun runs (Python 3.13, standard library
  only). It copies `keyframes.jpg` to `$MAKEFUN_OUTPUT_DIR/entry.png`
  and prints its path.
- `video.mp4`, `keyframes.jpg` — the video and its still sheet.
- `LICENSE` — MIT.

## Regenerating

```sh
python3 render.py --out video.mp4 --seconds 60
```

Then rebuild the sheet with the kit's commands (see `competition.yaml` in
the bounty kit) and re-check it before submitting.

## Competition

[Astral Age Sprint: One Minute of Star Magic](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
on [make.fun](https://make.fun/) — 30–90 second vertical MP4 pilot,
original characters, visuals and sound only.
