// The help text of every setting: what it does and suggested values.
import { ANC_CLARIFICATIONS } from './clarificationsAnc.ts';
import { SPEECH_GATE_CLARIFICATIONS } from './clarificationsSpeechGate.ts';
import { EQ_MAX_DB } from './eqLimits.ts';

export interface ParamClarification {
  title: string;
  desc: string;
  higher: string;
  lower: string;
  suggestions: string;
  // Names of the two rows when the setting is a choice, not a number.
  higherTag?: string;
  lowerTag?: string;
}

export const PARAM_CLARIFICATIONS = {
  ...ANC_CLARIFICATIONS,
  ...SPEECH_GATE_CLARIFICATIONS,
  gate_thresh: {
    title: 'Open Threshold',
    desc: 'The volume level required to open the gate and let your voice through.',
    higher: 'Gate stays closed more aggressively; only loud speech opens it. May cut off quiet words.',
    lower: 'Gate opens easily for quiet whispers, but may leak background keyboard clicks or fan hum.',
    suggestions: 'Default: -42 dB | Quiet room: -48 dB | Loud keyboard: -36 dB'
  },
  gate_close_thresh: {
    title: 'Close Threshold (Hysteresis)',
    desc: 'The level below which the gate closes. Setting this lower than the Open Threshold prevents rapid stuttering on trailing words.',
    higher: 'Closes earlier, closer to opening level. Can cause chatter or fluttering on trailing syllables.',
    lower: 'Allows natural speech decay before shutting, ensuring smooth sentences.',
    suggestions: 'Keep 4 to 8 dB below Open Threshold (Default: -48 dB)'
  },
  gate_attack: {
    title: 'Attack Time',
    desc: 'How quickly the gate transitions from muted to fully open once voice is detected.',
    higher: 'Gate opens slowly; initial consonants like "P", "T", or "K" may sound clipped or muffled.',
    lower: 'Instantaneous opening. Voice starts cleanly without swallowing your first syllable.',
    suggestions: 'Standard vocal: 1.0 – 2.5 ms (Default: 2.0 ms)'
  },
  gate_hold: {
    title: 'Hold Time',
    desc: 'How long the gate waits before beginning to close after speech drops below the threshold.',
    higher: 'Keeps gate open during brief natural pauses between words, eliminating choppy speech.',
    lower: 'Gate begins closing immediately when you pause, risking premature sentence cutoffs.',
    suggestions: 'Conversational speech: 40 – 80 ms (Default: 60 ms)'
  },
  gate_lookahead: {
    title: 'Pre-Open (Lookahead)',
    desc: 'Delays the audio by this much so the gate is already open when your voice crosses the threshold. Keeps the quiet build-up of the first syllable instead of jumping straight to full loudness. The gate also stays open this much longer at the end of a word.',
    higher: 'Longer soft word starts survive, at the cost of that much extra delay.',
    lower: 'Less delay; quiet starts of words below the threshold are muted. Off = no delay.',
    suggestions: '20 ms (Default) | 40 ms with a high threshold or slow word starts | Off when every millisecond counts'
  },
  gate_release: {
    title: 'Release Time',
    desc: 'How long the gate takes to smoothly fade to silence after the hold period expires.',
    higher: 'Smooth, natural decay. Prevents abrupt sentence cutoffs.',
    lower: 'Snaps shut quickly. Eliminates background room noise, but can sound unnatural.',
    suggestions: 'Conversational speech: 100 – 150 ms (Default: 120 ms)'
  },
  gate_auto_floor: {
    title: 'Auto Floor Guard (Anti-Latch)',
    desc: 'Keeps room noise from holding the gate open: it opens at least 6.5 dB above the measured noise of the room and closes at least 2.5 dB above it, even if your thresholds are lower.',
    higher: 'The thresholds rise when the room gets louder. Recommended with open speakers or a noisy room.',
    lower: 'Only your own thresholds count. A threshold below the room noise leaves the gate open.',
    suggestions: 'On (Default)',
    higherTag: 'On',
    lowerTag: 'Off'
  },
  gate_floor: {
    title: 'Floor Attenuation',
    desc: 'How much the audio is muted when the gate is closed.',
    higher: 'Leaves subtle natural room tone (e.g. -40 dB) instead of total dead air.',
    lower: 'Total silence (-80 dB to -96 dB); completely silences room hum between words.',
    suggestions: 'Full silence: -80 dB | Broadcast natural room presence: -60 dB'
  },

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
    suggestions: 'Spoken dialogue: 10 – 25 ms (Default: 15 ms)'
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
    suggestions: 'Typical compensation: +3.0 to +5.0 dB (Default: +4.0 dB)'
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
    higher: 'Aggressive clamp (6:1 to 10:1 ratio); yelling stays at conversational volume.',
    lower: 'Natural dynamics (2:1 to 3:1 ratio); preserves louder expressive bursts.',
    suggestions: 'Gamer screaming / rage laughs: 70% to 90% | Natural dialogue: 40% to 50%'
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
    higher: 'Peak detection reacts to the single loudest sample; clamps fast transients and plosives hard.',
    lower: 'RMS averaging follows the perceived loudness of a whole syllable; smoother, more natural vocal leveling.',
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
    desc: '2nd-order Butterworth high-pass on the detector input only (the audio path is untouched).',
    higher: 'Removes desk rumble and plosive energy from the detector so low bass no longer triggers compression.',
    lower: '0 Hz (off) lets the full band drive the detector; bass-heavy sources will pump the vocal gain.',
    suggestions: 'Vocal default: 100 Hz (Default) | Rumble-heavy desks: 120 Hz | Natural body: 80 – 90 Hz'
  },
  comp_auto_release: {
    title: 'Adaptive (Program-Dependent) Release',
    desc: 'Dual-stage charge-form release that shortens on fast peaks and lengthens on sustained loud speech.',
    higher: 'On: recovery adapts to program material, reducing both distortion and audible pumping.',
    lower: 'Off: the manual release slider value is used verbatim for a fixed, predictable recovery.',
    suggestions: 'Leave On for live vocals (Default); turn Off only when replicating a fixed hardware behaviour'
  },


  hpf_cutoff: {
    title: 'Cutoff Frequency',
    desc: 'Eliminates sub-audible low rumble, mechanical desk bumps, and plosive wind ("P", "B" pops) below this frequency.',
    higher: 'Thins out the low-end; helps boomy microphones, but values above 120 Hz will make male voices sound tinny.',
    lower: 'Preserves full chest resonance and warm bass, but allows desk vibrations and AC hum through.',
    suggestions: 'Male voices: 70 – 85 Hz | Female voices: 80 – 100 Hz | Desk boom: 90 Hz'
  },
  hpf_slope: {
    title: 'Filter Slope Order',
    desc: 'How steep the low-cut frequency roll-off curve is.',
    higher: '24 dB/oct (4th order); brickwall steep attenuation for heavy desk vibrations or cheap boom arms.',
    lower: '6 dB/oct (1st order) is the gentlest; 12 dB/oct (2nd order) is a smooth, natural low-end taper.',
    suggestions: 'Close microphone voice: 18 dB/oct (Default)'
  },
  hpf_q: {
    title: 'Resonance / Q-Factor',
    desc: 'Damping behavior at the cutoff point. Butterworth response is Q=0.707 (maximally flat passband).',
    higher: 'Adds a resonant bass bump right above the cutoff frequency, giving an artificial bass punch.',
    lower: 'Gentler, more gradual roll-off without any resonance peak.',
    suggestions: 'Butterworth neutral: 0.707 (Default)'
  },

  denoise_model: {
    title: 'Noise removal model',
    desc: 'The AI model that separates your voice from the noise. The list shows the models that suit the device above. Automatic tests the speed when the app starts and keeps the best one that is fast enough. Another model restarts the app.',
    higherTag: 'Cleaner',
    higher: 'Inworld, DPDFNet-8 and FastEnhancer-M: cleaner voice, more work.',
    lowerTag: 'Lighter',
    lower: 'DPDFNet-2 and FastEnhancer-S: less work.',
    suggestions: 'Leave it on Automatic.'
  },
  denoise_limit: {
    title: 'Strength',
    desc: 'How much the background may be turned down, in decibels. The rest of your microphone signal is mixed back in.',
    higher: 'Quieter background; at full strength only the cleaned voice is heard.',
    lower: 'Some room sound stays; the voice sounds more natural.',
    suggestions: 'Normal room: Balanced (28 dB). Noisy room: Strong (42 dB) or Maximum.'
  },
  denoise_fail: {
    title: "When the PC can't keep up",
    desc: 'What plays for the moments when the model is too late.',
    higherTag: 'Mute',
    higher: 'Nothing is heard until noise removal recovers.',
    lowerTag: 'Let my mic through',
    lower: 'You stay audible, with the noise.',
    suggestions: 'Let my mic through (default).'
  },
  denoise_stability: {
    title: 'Extra stability buffer',
    desc: 'Extra time the noise remover gets before audio is due.',
    higher: 'Less late audio, more delay.',
    lower: 'Less delay.',
    suggestions: '0 ms unless Advanced shows late audio.'
  },
  denoise_device: {
    title: 'Run noise removal on',
    desc: 'The part of your computer that does the work. Automatic uses the processor, so your games keep the whole graphics card. On a Mac it uses the graphics part once Inworld is installed.',
    higherTag: 'Graphics card or AI processor (NPU)',
    higher: 'Takes the work off the processor. A second card is best, because games do not use it.',
    lowerTag: 'Processor',
    lower: 'Works on every computer.',
    suggestions: 'Automatic; or your second graphics card or NPU if you have one.'
  },
  lim_ceiling: {
    title: 'Brickwall Ceiling',
    desc: 'The absolute maximum digital volume peak that will ever be output to the virtual device.',
    higher: '0.0 dBFS; maximum digital loudness, but risks inter-sample distortion in lossy encoders like Discord Opus.',
    lower: 'Leaves safety headroom (-1.0 dBFS) so unexpected screams or laugh bursts never clip downstream.',
    suggestions: 'Broadcast safety standard: -0.5 dBFS to -1.0 dBFS'
  },
  lim_release: {
    title: 'Limiter Release Time',
    desc: 'How quickly the limiter releases attenuation after an extreme peak occurs.',
    higher: 'Smooth recovery, prevents distortion on prolonged loud yells.',
    lower: 'Returns to normal conversation volume rapidly after a sudden clap or bump.',
    suggestions: 'Safe voice limit: 40 – 70 ms (Default: 50 ms)'
  },
  lim_reaction: {
    title: 'Scream Clamp Reaction Speed',
    desc: 'How quickly the brickwall limiter releases attenuation after clamping an extreme screaming spike.',
    higher: 'Smooth voice decay (75 ms); broadcast standard, avoids abrupt volume dips.',
    lower: 'Fast instantaneous recovery (35 ms); ideal for high-intensity gaming with rapid shout bursts.',
    suggestions: 'Gaming / Screaming: Fast | Podcast / Dialogue: Smooth'
  },
  lim_lookahead: {
    title: 'Lookahead Buffer',
    desc: 'Pre-analyzes audio a few milliseconds ahead so the limiter can start clamping before a sharp peak strikes.',
    higher: 'Guarantees zero transient clip distortion, but introduces an extra 2–3 ms of headphone monitoring latency.',
    lower: 'Minimum possible latency (1.0 ms), but ultra-fast transients might graze the ceiling.',
    suggestions: 'Balanced: 1.5 ms (Default)'
  },
  lim_hold: {
    title: 'Peak Hold Time',
    desc: 'Minimum time the limiter keeps its maximum attenuation before it is allowed to recover.',
    higher: 'Longer hold (1.0 ms) keeps sustained screams firmly pinned under the ceiling with no ripple.',
    lower: 'Short hold (0.5 ms) recovers immediately after the peak, keeping quiet words loud and natural.',
    suggestions: 'Gaming / screams: 0.5 ms | Opus-Discord: 0.75 ms | Broadcast: 1.0 ms'
  },
  lim_true_peak: {
    title: 'True-Peak (4× Inter-Sample) Guard',
    desc: 'Measures the reconstructed analogue waveform via 4× oversampling instead of only the stored samples.',
    higher: 'On: catches inter-sample peaks so lossy encoders (Opus/AAC) and DACs never overload.',
    lower: 'Off: sample-peak only; slightly less attenuation but inter-sample overshoot can clip downstream.',
    suggestions: 'Always leave On for streaming/Discord (Default: True-Peak On)'
  },
  lim_auto_release: {
    title: 'Adaptive (Program-Dependent) Release',
    desc: 'Charge-form release that slows down on sustained loud passages and speeds up on isolated peaks.',
    higher: 'On: prevents both low-frequency distortion on long yells and slow recovery after single claps.',
    lower: 'Off: uses the manual release slider value verbatim for a fixed, predictable recovery curve.',
    suggestions: 'Leave On for live vocals (Default); turn Off only to replicate a fixed hardware limiter'
  },

  eq_faders: {
    title: 'Graphic EQ Bands',
    desc: 'Changes the tone of your voice band by band. In the plot, the thick blue line is the curve you set, the thin green line is what you really get, and red shading marks what is removed.',
    higher: 'Boost (+dB); adds energy at that frequency (e.g. +3 dB at 4 kHz adds crisp vocal presence).',
    lower: `Cut (-dB); attenuates boxiness (e.g. -2 dB at 250–500 Hz cleans up muddy room reflections). At -${EQ_MAX_DB} dB the band is removed: HP (first band) also removes everything below it, LP (last band) everything above it, CUT only the band itself.`,
    suggestions: 'Rule of thumb: Cut narrow boxy mud first, boost broad presence gently (+1 to +3 dB).'
  },

  io_gain: {
    title: 'Signal Trim / Master Gain',
    desc: 'Digital volume adjustment applied at the start or end of the processing chain.',
    higher: 'Lifts a naturally quiet microphone before processing.',
    lower: 'Reduces digital level if the hardware microphone preamp is coming in too hot.',
    suggestions: 'Aim for raw microphone dialogue to sit around -18 to -12 dBFS (Default: 0.0 dB)'
  },
  io_smooth: {
    title: 'Parameter Zipper-Noise Smoothing',
    desc: 'Exponential ramp duration applied when changing gain or ceiling so live slider drags never click or pop.',
    higher: 'Ultra-smooth transitions (10–25 ms) during live automation.',
    lower: 'Instantaneous step response (0–5 ms) with minimal lag (Default: 5.0 ms).',
    suggestions: 'Real-time dialogue: 5.0 ms (Default) | Instant step tests: 0.0 ms'
  },
  aec_loop: {
    title: 'Cancel Speakers Feedback Loop',
    desc: 'Uses Windows WASAPI speaker loopback audio as a real-time far-end reference to subtract speaker playback before it loops back through your mic.',
    higher: 'ON: Adapts a PBFDAF linear echo model + residual post-filter against the active playback speakers.',
    lower: 'OFF: Disables speaker loopback subtraction (useful if wearing closed headphones and only using Room Dereverb).',
    suggestions: 'Enable whenever using desk speakers, soundbars, or open-back headphones.'
  },
  aec_ref_device: {
    title: 'Speaker Loopback Reference Endpoint',
    desc: 'Selects which Windows audio playback endpoint feeds the AEC reference path (zero-latency WASAPI loopback).',
    higher: 'Choose your exact active speaker output if multiple audio devices exist.',
    lower: 'Default follows your current Windows Default Playback Speakers.',
    suggestions: 'Recommended: Windows Default Playback Speakers (Auto)'
  },
  aec_strength: {
    title: 'AEC Cancellation Strength',
    desc: 'Controls overall aggressiveness of both the adaptive PBFDAF filter step rate and residual spectral echo suppression.',
    higher: 'Maximum speaker suppression (80–100%), cutting stubborn room speaker tail at slightly higher residual gating risk.',
    lower: 'Gentle cancellation (30–60%) preserving full natural ambient bloom during double-talk.',
    suggestions: 'Desk speakers: 75% (Default) | Loud far speakers: 85–95%'
  },
  aec_dereverb: {
    title: 'Room Echo / Dereverb',
    desc: 'Suppresses late room reflections ("boxy hall echo") caused by hard walls in untreated rooms, sharing the 512-pt STFT pass.',
    higher: 'Stronger dereverb (55–80%) makes untreated rooms sound closer and drier.',
    lower: 'Subtle (25–45%) reduces hollow tails without thinning vocal warmth.',
    suggestions: 'Untreated room / distant mic: On at 45–65%'
  },
  aec_tail: {
    title: 'Adaptive Filter Tail Length',
    desc: 'Duration of acoustic impulse response memory modeled by the partitioned FFT adaptive filter.',
    higher: '200–256 ms handles large, reverberant rooms where speaker reflections bounce multiple times.',
    lower: '64–128 ms uses less CPU and converges faster in dry desk setups.',
    suggestions: 'Near-field desk monitors: 128 ms | Large reverberant room: 200 ms'
  },
  aec_delay: {
    title: 'Bulk Acoustic & USB Buffering Delay',
    desc: 'Aligns Windows loopback audio against mic arrival timing before the adaptive filter.',
    higher: 'Manual Delay lets you lock a measured ms offset.',
    lower: 'Auto (GCC-PHAT) continuously locks onto speaker-to-mic propagation delay (0–250 ms).',
    suggestions: 'Recommended: Auto (GCC-PHAT)'
  },
  aec_step: {
    title: 'PBFDAF Adaptation Step Size',
    desc: 'Controls how quickly the partitioned frequency-domain NLMS weights adapt to speaker movement or room changes.',
    higher: '0.60–0.85 adapts rapidly after moving your mic or chair, slightly noisier steady state.',
    lower: '0.20–0.45 gives deep steady-state cancellation and strong robustness to vocal bursts.',
    suggestions: 'Balanced: 0.45 (Default)'
  },
  aec_dtd: {
    title: 'Double-Talk Detector Sensitivity',
    desc: 'Detects when you speak at the same time your speakers play. While you do, the leftover-echo cut and the howl guard hold back so your own voice is not taken away.',
    higher: 'More eager voice protection (0.70–0.85) — more leftover echo may come through while you speak.',
    lower: 'Balanced (0.45–0.55) allows rapid echo convergence while protecting vocal timbre.',
    suggestions: 'Default: 0.55'
  },
  aec_res: {
    title: 'Residual Echo Suppression Depth',
    desc: 'Post-filter spectral suppression applied to leftover non-linear speaker harmonics after PBFDAF subtraction.',
    higher: '24–36 dB crushes faint speaker bleed.',
    lower: '12–18 dB keeps speech transparent when speakers and voice overlap.',
    suggestions: 'Balanced: 18 dB (Default)'
  },
  aec_floor: {
    title: 'Spectral Post-Filter Gain Floor',
    desc: 'Minimum linear attenuation cap applied in the spectral post-filter so background tone never chops to harsh digital zeros.',
    higher: '-12 to -18 dBFS leaves soft natural room ambience.',
    lower: '-30 to -45 dBFS produces near-silent speaker muting between phrases.',
    suggestions: 'Default: -24 dBFS'
  },
  aec_rt60: {
    title: 'Estimated Room RT60 Decay',
    desc: 'Target room reverberation decay constant used by the exponential spectral decay estimator.',
    higher: '700–1200 ms models concrete, glass, or tiled halls with long echoes.',
    lower: '200–450 ms fits carpeted bedrooms or desk nooks.',
    suggestions: 'Typical untreated bedroom/office: 450 ms (Default)'
  },
  aec_early: {
    title: 'Early Reflections Protection Boundary',
    desc: 'Time offset dividing beneficial early chest reflections from smeared late room reverb tails.',
    higher: '45–60 ms preserves natural room warmth longer before suppressing late decay.',
    lower: '20–32 ms starts dereverb earlier for a very dry studio close-mic tone.',
    suggestions: 'Default: 32 ms'
  },
  gate_rms_window: {
    title: 'RMS Integration Window',
    desc: 'Length of the averaging window the RMS level detector measures over.',
    higher: 'Longer windows ignore short peaks and react more calmly.',
    lower: 'Shorter windows follow the start of a syllable more closely.',
    suggestions: '15 ms (Default)'
  },
  gate_sidechain: {
    title: 'Sidechain Voice Bandpass',
    desc: 'The gate judges loudness on the voice range only. Your sound itself is not filtered.',
    higherTag: 'On',
    higher: 'On: rumble and hiss do not open the gate.',
    lowerTag: 'Off',
    lower: 'Off: every sound counts, at any pitch.',
    suggestions: 'On (Default)'
  },
  gate_sc_hpf: {
    title: 'Sidechain High-Pass',
    desc: 'Sounds below this pitch are not counted when the gate measures loudness.',
    higher: 'Ignores more rumble and desk thumps.',
    lower: 'Counts deep voices fully.',
    suggestions: '250 Hz (Default)'
  },
  gate_sc_lpf: {
    title: 'Sidechain Low-Pass',
    desc: 'Sounds above this pitch are not counted when the gate measures loudness.',
    higher: 'Counts sharp consonants fully.',
    lower: 'Ignores more hiss and key clicks.',
    suggestions: '4500 Hz (Default)'
  },
  comp_lookahead: {
    title: 'Lookahead Buffer',
    desc: 'Delays the sound a little so the compressor turns down before a loud peak arrives.',
    higher: 'Catches sudden shouts better, with more delay.',
    lower: '0 ms adds no delay.',
    suggestions: '0 ms (Default)'
  },
  io_mic: {
    title: 'Recording Input Microphone',
    desc: 'The microphone your voice is taken from.',
    higherTag: 'Better',
    higher: 'A headset or a USB microphone near your mouth gives the cleanest voice.',
    lowerTag: 'Weaker',
    lower: 'A webcam or laptop microphone picks up much more room.',
    suggestions: 'The microphone closest to your mouth'
  },
  io_dc_block: {
    title: '5 Hz DC Offset Blocker',
    desc: 'Removes a constant offset that some microphones add to the signal.',
    higherTag: 'On',
    higher: 'On: the signal stays centred, which leaves the full level range free.',
    lowerTag: 'Off',
    lower: 'Off: the signal passes as the microphone delivers it.',
    suggestions: 'On (Default)'
  },
  io_polarity: {
    title: 'Polarity',
    desc: 'Turns the signal upside down. You cannot hear it on one microphone alone.',
    higherTag: 'Inverted',
    higher: 'Inverted: for a cable or device that delivers the signal reversed, or when two mixed microphones sound thin.',
    lowerTag: 'Normal',
    lower: 'Normal: the usual choice.',
    suggestions: 'Normal (Default)'
  },
  io_stream: {
    title: 'Stream Into Virtual Input',
    desc: 'Sends your finished sound to a virtual cable, so that Discord, OBS or Zoom can use it as a microphone.',
    higherTag: 'Set',
    higher: 'Pick the playback side of the cable here, then pick the matching microphone in the other program.',
    lowerTag: 'None',
    lower: 'None: only this app hears the result.',
    suggestions: 'A virtual cable such as CABLE Input'
  },
  io_cap: {
    title: 'Output Volume Cap (Ceiling)',
    desc: 'The loudest level the output sends on. Anything louder is held there.',
    higher: '0 dBFS uses the whole range.',
    lower: 'A lower cap leaves room, but holds loud moments back sooner.',
    suggestions: '0 dBFS (Default)'
  },
  aec_guard: {
    title: 'Divergence Guard',
    desc: 'Watches the echo canceller and resets it when its estimate of the echo goes wrong.',
    higherTag: 'On',
    higher: 'On: a wrong estimate is dropped at once, so echo removal does not add noise.',
    lowerTag: 'Off',
    lower: 'Off: it is left to recover on its own.',
    suggestions: 'On (Default)'
  }
} satisfies Record<string, ParamClarification>;

/** The key of one setting's help. */
export type HelpKey = keyof typeof PARAM_CLARIFICATIONS;
