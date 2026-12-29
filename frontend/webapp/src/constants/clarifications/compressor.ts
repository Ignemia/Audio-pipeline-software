// The help texts of the settings of the compressor.
import type { ParamClarification } from '../clarifications.ts';

export const COMPRESSOR_CLARIFICATIONS = {
  comp_thresh: {
    title: 'Compression Threshold',
    desc: 'The level above which volume taming begins. Peaks louder than this threshold get squashed.',
    higher: 'Only extreme shouts and sudden loud laughter get compressed; normal dialogue remains untouched.',
    lower: 'Compresses continuously on almost every word; creates a tight, highly squashed broadcast vocal consistency.',
    suggestions: 'Standard vocal: -18 dB to -22 dB (Default: -20 dB)'
  },
  comp_ratio: {
    title: 'Compression Ratio',
    desc: 'How aggressively loud peaks are turned down once they cross the threshold.',
    higher: 'Heavy leveling (e.g. 6:1 to 10:1); locks volume strictly in place like an FM radio host.',
    lower: 'Gentle, transparent leveling (e.g. 2:1 to 3:1); preserves natural voice dynamic expression.',
    suggestions: 'Streaming/Gaming vocal: 3:1 to 4:1 (Default: 3.5:1)'
  },
  comp_knee: {
    title: 'Soft Knee Width',
    desc: 'Curves the transition into compression around the threshold, making onset smoother and less noticeable.',
    higher: 'Gradual, silky transition; virtually inaudible compression even at higher ratios.',
    lower: 'Hard knee (0 dB); sudden abrupt clamp at exact threshold, punchy but more noticeable.',
    suggestions: 'Smooth vocals: 4 – 8 dB (Default: 6 dB)'
  },
  comp_attack: {
    title: 'Compressor Attack',
    desc: 'How quickly the compressor clamps down on sudden loud vocal peaks.',
    higher: 'Lets initial vocal transient punch slip through before clamping down, giving speech presence.',
    lower: 'Clamps down instantly on every syllable peak; smoother, but can sound slightly flat if set too fast.',
    suggestions: 'Spoken dialogue: 10 – 25 ms (Default: 12 ms)'
  },
  comp_release: {
    title: 'Compressor Release',
    desc: 'How fast volume returns to normal after a loud peak subsides.',
    higher: 'Smooth, sustained volume control; prevents audible "pumping" volume surges.',
    lower: 'Quick volume recovery; can make quiet details pop, but rapid volume breathing artifacts can occur.',
    suggestions: 'Vocal natural release: 80 – 140 ms (Default: 100 ms)'
  },
  comp_makeup: {
    title: 'Makeup Gain',
    desc: 'Output volume boost to compensate for gain lost during peak compression.',
    higher: 'Brings overall vocal loudness up significantly in Discord/OBS/stream without clipping.',
    lower: 'Maintains original vocal loudness levels.',
    suggestions: 'Typical compensation: +2.0 to +5.0 dB (Default: +2.5 dB)'
  },
  comp_even_volume: {
    title: 'Even Out My Volume',
    desc: 'Makes your whispers louder and your yells quieter, so others hear you at an even volume. The bar shows how loud you come out. While you speak it should end in the green Target Window.',
    higherTag: 'Whisper Lift',
    higher: 'How much your quiet speech is made louder right now.',
    lowerTag: 'Scream Tamed',
    lower: 'How much a loud moment is turned down right now. 0 dB: nothing is too loud.',
    suggestions: 'Too quiet or too loud all the time: Target Output Volume | Only whispers: Boost Whispers | Only shouts: Limit Yells'
  },
  comp_whisper_boost: {
    title: 'Boost Whispers (Quiet Speech Lift)',
    desc: 'Amplifies soft whispers and quiet dialogue up into the clear target volume window.',
    higher: 'Lifts faint whispers, breathy syllables, and distant speech up to clear speaking volume.',
    lower: 'Leaves soft speech at its natural low volume.',
    suggestions: 'Conversational streaming: +5.0 to +7.0 dB | Late night whispers: +9.0 to +11.0 dB'
  },
  comp_yell_tame: {
    title: 'Limit Yells (Ear Saver)',
    desc: 'Clamps down heavily on sudden screams, loud laughter, and shout spikes so they never blast listeners.',
    higher: 'Aggressive clamp (6:1 to 8:1 ratio); yelling stays at conversational volume.',
    lower: 'Natural dynamics (2:1 to 3:1 ratio); preserves louder expressive bursts.',
    suggestions: 'Gamer screaming / rage laughs: 5:1 to 7:1 | Natural dialogue: 3.5:1 to 4:1'
  },
  comp_target_vol: {
    title: 'Target Output Volume (Uniform Level)',
    desc: 'Sets the final listening volume of your leveled voice. All whispers and screams are normalized around this loudness.',
    higher: 'Louder overall stream volume (+3.0 to +6.0 dB) for noisy platforms or quiet microphones.',
    lower: 'Comfortable softer listening volume (-3.0 to -6.0 dB) for intimate late-night chat.',
    suggestions: 'Discord / Twitch standard: 0.0 dB | YouTube / Broadcast loud: +3.0 dB'
  },
  comp_detect_mode: {
    title: 'Sidechain Level Detector Mode',
    desc: 'Chooses how the compressor measures incoming loudness before deciding how much to turn down.',
    higherTag: 'Peak',
    higher: 'Reacts to the single loudest sample; clamps fast peaks and plosives hard.',
    lowerTag: 'RMS',
    lower: 'Follows how loud a whole syllable sounds; smoother, more natural leveling.',
    suggestions: 'Vocal streaming / podcasting: RMS (Default) | Percussive or plosive-heavy sources: Peak'
  },
  comp_rms_window: {
    title: 'RMS Integration Window',
    desc: 'Length of the averaging window the RMS detector integrates over (2 – 30 ms).',
    higher: 'Longer windows ignore short peaks; slower, calmer gain movement on sustained speech.',
    lower: 'Shorter windows track syllable onsets closely; faster response but more audible gain riding.',
    suggestions: 'Balanced speech: 10 ms (Default) | Fast scream capture: 5 ms | Very smooth: 12 – 15 ms'
  },
  comp_sc_hpf: {
    title: 'Sidechain High-Pass Filter',
    desc: 'Keeps desk rumble and “P” pops from turning your voice down. They stay in the sound; the compressor only stops reacting to them.',
    higher: 'More of the deep sounds are ignored.',
    lower: '0 Hz (off): deep sounds count too, so your voice may get quieter with every rumble.',
    suggestions: 'Voice: 100 Hz (Default) | Desk with much rumble: 120 Hz | Deep voice: 80 – 90 Hz'
  },
  comp_auto_release: {
    title: 'Adaptive (Program-Dependent) Release',
    desc: 'Brings the volume back quickly after a short loud sound, and slowly after long loud speech.',
    higherTag: 'On',
    higher: 'The return fits what you say, with less distortion and fewer jumps in volume.',
    lowerTag: 'Off',
    lower: 'The release slider is used as it is, so the return always takes the same time.',
    suggestions: 'Leave On for speech (Default)'
  },
  comp_lookahead: {
    title: 'Look-ahead',
    desc: 'Delays the sound a little so the compressor turns down before a loud peak arrives.',
    higher: 'Catches sudden shouts better, with more delay.',
    lower: '0 ms adds no delay.',
    suggestions: '0 ms (Default)'
  }
} satisfies Record<string, ParamClarification>;
