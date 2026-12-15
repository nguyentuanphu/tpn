# Sparkle Valley: two Facebook Reels for December 2026

Four vertical videos (1080 x 1920, 30 fps, H.264 + AAC), the two Reels of
[the December Facebook plan](../../docs/launch-2027/channels/facebook-dec-2026.md) ("The two videos"), each made fully in
Vietnamese and fully in English (voice and captions). Made 8 Dec 2026 (Sydney time, AEDT) from real moving footage of
the game (v1.08, built from this branch), recorded frame by frame. Nothing here has been posted: the owner watches both
languages first.

| Video | Files | Post |
|---|---|---|
| A. The valley gets ready for Christmas | `video-a-christmas-vi.mp4`, `video-a-christmas-en.mp4` | post 6 |
| B. One tap, two languages | `video-b-two-languages-vi.mp4`, `video-b-two-languages-en.mp4` | post 9 (and launch week) |

Each video has a cover picture next to it (`<video>-cover.jpg`, 1080 x 1920: the headline in its language, a frame of
the film, the logo and sparklevalley.au), also built into the mp4 as its cover.

## What is in them

**Video A** (21.9 s): Aussie Corner dressed for Christmas (presents, garland arches, bunting) under a summer sky;
a slow walk down a Sài Gòn street at sunset under the Christmas bunting; Sydney's Harbour Bridge in sunshine; the
festival table on Christmas Day (the speech box "Here is a Christmas cookie...", then the festival present card) and Pass
the Parcel; the evening light show over Aussie Corner at dusk; the end card.

**Video B** (21.0 s Vietnamese, 21.6 s English): the title screen, where one tap changes English to Tiếng Việt (the English film taps the
other way); Letter Hunt (a letter found, its word shown); Lantern Letters (a letter traced with a finger until the
lantern lights); Count With Me (each picture tapped and counted, then the number); the folk tale Thánh Gióng read
aloud, a page turning; the end card.

Every shot is 3 to 5 s with a slow zoom and a soft cross-fade with sparkles; each line is captioned in the game's font
(Baloo 2), white with a soft shadow, with the shot's big word above; a soft ring shows each tap. The voice is Azure
neural speech (en-AU Natasha, vi-VN Hoài My); the music is the ad kit's own jingle (`../source/music.py`), quietly
underneath. The end card: the logo, the name, sparklevalley.au and "Miễn phí · Không quảng cáo · Chơi được khi không có
mạng" / "Free · No ads · Plays offline". No child's name is spoken; everything on screen is the game's own art.

## How the footage is made

- The page's clock is taken over (`../source/filmrec.mts`), so each frame is exactly 1/30 s on, however slow the machine.
- Christmas: the device's date is moved to 25 Dec 2026, 17:35 (`source/reel.mts` `dateShift`), so the game decorates
  Aussie Corner, Town, Sydney and Sài Gòn as on the day and the evening light show is on (17:30 when an under-5 plays).
  The festival table uses the grown-ups' preview (`?festival=christmas`, as Sparkle Studio's Preview button). No game
  file is changed.
- World shots hide the HUD and the floating name signs (`worldOnly`); the camera glides on a set path (`cine`).
- The right answers are read from the game's own screen (the question line; the pictures to count).

## Making them again

```bash
node tools/build.mts && python3 -m http.server 8765 &      # from the repo root
cd marketing/reels-dec-2026/source
node voice.mts                     # only lines not recorded yet (needs AZURE_SPEECH_KEY and AZURE_SPEECH_REGION)
./record.sh /tmp/reels             # all the footage, about 30 minutes here (frames are not kept in the repo)
./make-all.sh /tmp/reels           # the four mp4s and their covers, about 5 minutes
```

Video A's world shots (A1, A2, A3, A5) are recorded once (`a-world`, no words on screen) and the table shots (A4a,
A4b) once per language (`a-vi`, `a-en`); `make-all.sh` puts them together. One shot can be recorded again alone:
`node rec-a.mts world /tmp/reels/a-world A5`. Where the words sit on each shot (away from the game's own buttons and
words) is the `LAYOUT` table in `make.mts`.

| File | What it does |
|---|---|
| `source/lines.mts` | the shots, their lengths, voice lines and big words (from the plan) |
| `source/voice.mts` | records the voice lines (`source/voice/`) |
| `source/reel.mts` | the recorder: date, clock, tap ring, finger, hiding the HUD |
| `source/rec-a.mts`, `source/rec-b.mts` | the footage of each video |
| `source/make.mts` | captions, end card, cover, zoom, cross-fades, sound, the mp4 |
| `source/record.sh`, `source/make-all.sh` | everything, in order |
