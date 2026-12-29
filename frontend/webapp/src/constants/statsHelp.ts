// The help text of every value on the Stats page.
export const STATS_HELP = {
  ECHO_TILE: 'How much quieter the app makes the echo of your speakers. Higher is better.',
  LOOPBACK_LEVEL:
    'How loud your speakers play. The app compares it with the microphone to find the echo.',
  HOWL_GUARD:
    'Stops whistling between speakers and microphone. Notching (2) means that it holds down '
    + 'two narrow frequency ranges now.',
  ROOM_DEREVERB: 'How much echo of the room itself is taken out of your voice.',
  INPUT_TILE:
    'The loudest moment of your microphone. 0 dBFS is the maximum, above it the sound distorts.',
  DC_OFFSET: 'A constant shift of the microphone signal. Close to 0 is normal.',
  ROOM_FLOOR: 'How loud your room is while you do not speak. Lower is better.',
  OUTPUT_TILE: 'How much louder the sound could get before it distorts.',
  OUTPUT_PEAK: 'The loudest moment of the sound that leaves the app. 0 dBFS is the maximum.',
  STREAM_TILE: 'How often sound was lost on the way into the virtual input. The number should not grow.',
  BUFFER:
    'Sound that waits to be played, so that short hiccups are not heard. It is part of the '
    + 'total delay.',
  DRIFT:
    'How much the clocks of your two sound devices differ, in millionths. The app evens it out.',
  MICROPHONE_LOSSES:
    'How often sound of your microphone was lost before the filters got it. If the number grows, '
    + 'choose a larger buffer size in Settings.',
  COMPRESSOR_TILE: 'How much quiet speech is turned up now.',
  SCREAM_TAMED: 'How much loud speech is turned down now.',
  MOMENTARY_LOUDNESS:
    'How loud your voice sounds to people, measured over less than half a second.',
  LIMITER_TILE: 'How much the limiter turns down peaks now.',
  INPUT_TRUE_PEAK:
    'The loudest point before the limiter, including peaks between two measured values.',
  OUTPUT_TRUE_PEAK: 'The same after the limiter. It should stay below 0.',
  RMS: 'Average level of the sound. Speech is usually 10 to 20 dB below its peak.',
} as const;
