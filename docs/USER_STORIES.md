# Who Simply Voice is for

These six people guide our decisions. They are examples, not a limit: if you talk into a microphone, the app is for you too. Each one has a story, what they need, and a test scenario (`MANUAL_TESTING_PLAN.md`, Test Case 28).

How we get there is in [`docs/plans/m16_people_first_denoise_plan.md`](./plans/m16_people_first_denoise_plan.md). Everything below is built, but not yet tested with real people; the NPU and Mac parts have never been tried.

| # | Person | Computer | Microphone | What must not happen |
|---|---|---|---|---|
| 1 | The after-work League player | old and weak | cheap | the game stutters |
| 2 | The cinematic streamer | overpowered, but the graphics card is full | excellent, quiet room | the voice sounds processed |
| 3 | The Discord streamer | decent | good USB microphone | lost frames |
| 4 | The headset gamer | Ryzen 5 7600X, Radeon RX 7600 | noisy headset | whispers disappear |
| 5 | The meeting engineer | CAD workstation, small professional graphics card | meeting-room microphone on the desk | colleagues miss words |
| 6 | The therapist | Mac Studio | webcam or earbuds | the client hears a poor or broken voice |

---

## 1. The after-work League player

They work in construction, have little money to spare, and want to play League with their friends in the evening. The PC is old, the microphone was the cheapest one, and the family is in the next room.

> As someone with a weak PC, I want my friends to hear me clearly without my game getting slower, so that I can relax with them after work.

- **Needs:** almost no load, no graphics card use, no setup, nothing to buy.
- **We give them:** DPDFNet-8 on the processor, or DPDFNet-2, a lighter model, when the speed check finds the PC too slow for it. FastEnhancer on the graphics card if it has room. Noise removal stops working completely while they are silent.
- **Done when:** the frame rate does not change noticeably, friends stop asking them to repeat, and setup takes less than five minutes.

## 2. The cinematic streamer

They stream story games in 4K with every graphics setting at maximum. The room is soundproof and the microphone is excellent. A little noise is left: the PC fans, the chair, the air conditioning.

> As a streamer with a good room, I want the last bit of noise gone without anyone hearing that software touched my voice, and without giving up graphics quality.

- **Needs:** nothing extra on the main graphics card, because the game and the video encoder take all of it. A light touch. A delay they can set once in OBS.
- **We give them:** the choice of the processor, a **second graphics card** (Inworld, the strongest model, on NVIDIA; FastEnhancer on others) or an NPU with FastEnhancer. **Natural** strength, which only lowers noise by 12 dB.
- **Done when:** viewers cannot tell which clip was processed, the stream drops no frames, and quiet or emotional speech survives.

## 3. The Discord streamer

They play competitive games and stream them in 1440p to their friends. The microphone is a good USB model. Every frame counts.

> As a competitive player, I want to sound good on stream without losing frames.

- **Needs:** steady load, keyboard clicks gone.
- **We give them:** DPDFNet-8 on the processor, **Balanced** strength. Or FastEnhancer, a light model, on built-in graphics or the gaming card for those who need their processor for the game.
- **Done when:** average and lowest frame rates stay within 2% of the game without the app, and the keyboard cannot be heard between sentences.

## 4. The headset gamer

Their friends complain about the noise from the headset. Discord's Krisp cut out their whispers and did not deal with their yells.

> As a headset user, I want my friends to hear my whispers and my shouting at a comfortable level and nothing else, so that the complaints stop.

- **Needs:** whispers kept, shouting tamed, headset hiss and room noise gone.
- **We give them:** DPDFNet-8 on the processor, the speech gate's whisper preset, FastEnhancer on the Ryzen's built-in graphics as an alternative, and the compressor and limiter that lift whispers and hold back shouting.
- **Done when:** a whispered sentence arrives complete, a shout does not hurt, and a week passes without a complaint.
- **Our reading:** "yells" means their own shouting. Someone else yelling in the room is still a voice, and a noise remover keeps voices.

## 5. The meeting engineer

They spend the day in meetings, sharing AutoCAD plans and 3D models from Inventor or Plant 3D. An all-round meeting microphone stands on the desk, so it hears the whole room and the loudspeakers.

> As an engineer who presents all day, I want colleagues to understand every word while I turn a model on screen.

- **Needs:** echo and room sound removed, strong noise removal, CAD stays smooth, runs all day.
- **We give them:** echo cancellation and room dereverb first, then noise removal with the **Strong** setting on whatever is free: the professional graphics card, Intel's built-in graphics or NPU, or the processor.
- **Done when:** colleagues understand technical terms and numbers the first time, their own voices do not come back, and turning a 3D model feels the same as before.
- **Watch out:** company PCs often need an administrator to install a virtual microphone.

## 6. The therapist

They work from home on a Mac Studio, with video calls to clients and insurance companies. They overlooked the microphone and use the webcam's or their earbuds.

> As a therapist, I want my client to hear a calm, natural voice every time, so that the conversation is about them and not about my sound.

- **Needs:** the best voice quality, soft speech and breaths kept, reliability, privacy.
- **We give them:** Inworld, the strongest model, on the Mac's own graphics, which is idle during calls, or DPDFNet-8 on the processor. **Balanced** strength. The audio is processed on their own computer. A hint when Bluetooth earbuds lower the microphone quality.
- **Done when:** soft speech stays complete for a 50-minute session, nothing has to be adjusted, and the app never records without being asked.
- **Watch out:** full Mac support, including the virtual microphone, comes with the separate Rust version. We make no claim about medical privacy rules.

---

## What all six have in common

1. Each computer has something idle: the processor, a second graphics card, an NPU or the Mac's graphics. **Everyone chooses where noise removal runs**, and it never has to be the card the game needs.
2. They pause more than they talk. **While they are silent, noise removal should cost nothing.**
3. None of them wants to learn audio engineering. **One question ("What do you do?") should set everything up.**
