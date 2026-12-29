# Voice Presets for the Graphic EQ

Question: which equalizer curves do people use for the voices we want to offer? Accessed 2026-12-24.

There is no ranking of "most used" voice presets, and the sources mostly give frequency ranges, few of them with dB
values. Several are company blogs. The curves in the plan are therefore our own, built from the ranges below and kept
small (at most 4 dB up). They still need listening tests.

| Topic | What the sources say | Source |
|---|---|---|
| Radio host | Low cut 80-120 Hz; 200-400 Hz down 2-3 dB; 3-5 kHz up 1-2 dB; one popular Elgato preset cuts 6 dB at 345 Hz and lifts 144 Hz | [StreamHub](https://streamhub.world/streamer-blog/equipment/4003-optimizing-microphone-eq-settings-for-professional-broadcast-clarity/), [Elgato](https://marketplace.elgato.com/audio/presets) |
| Walkie talkie | Only 300 Hz to 3 kHz remains; 200-250 Hz to 3.5 kHz if words get lost. Real ones also distort, compress and hiss | [VoxBooster](https://voxbooster.com/blog/radio-voice-effect) |
| ASMR | 60-100 Hz down 2-3 dB, 2-6 kHz up 1-2 dB, 8-12 kHz up 1 dB. One unnamed author: weak evidence | [DeckReady](https://dj-master-web.vercel.app/en/blog/asmr-recording-mastering-en) |
| Clarity | Consonants lie at 1.5-4 kHz; lift 1-5 kHz, usually by 1-3 dB | [ProSoundWeb](https://www.prosoundweb.com/church-sound-how-to-eq-speech-for-maximum-intelligibility/), [iZotope](https://www.izotope.com/en/learn/how-to-eq-vocals), [eMastered](https://emastered.com/blog/female-vocal-eq) |
| Nasal | Cut where it honks, usually 800 Hz to 1.5 kHz | [Sound On Sound](https://www.soundonsound.com/sound-advice/q-can-use-eq-fix-my-nasal-sounding-vocals) |
| Low voice | Body 150-300 Hz, boomy at 200-250 Hz, boxy at 500 Hz | [eMastered](https://emastered.com/blog/male-vocal-eq) |
| High voice | Low cut 80-150 Hz, warmth 130-300 Hz, 300-400 Hz down 2-3 dB, hiss 6-10 kHz down 2-3 dB | [eMastered](https://emastered.com/blog/female-vocal-eq) |

General Boost, Dynamic Voice, Balanced and For Extreme Voices have no direct source; they combine the ranges above.

## Checked with the real equalizer

Every curve was run through `EqNode` with 15 bands at 48 kHz: the response stays within 0.6 dB of each point. On the
three clean voices in `tests/samples` the loudness changes by -1.6 to +1.2 dB, by +2.4 dB for General Boost and by up
to -2.6 dB for Walkie Talkie (measured on 2026-12-29). Two speakers have low voices (about 90 to 150 Hz), one a higher
voice (about 115 to 265 Hz); on that one the High curves change the loudness by -1.1 to +1.2 dB.
