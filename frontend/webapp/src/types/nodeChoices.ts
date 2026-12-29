// The words of the choice settings that more than one part of the page uses.
/** How a level is measured, in the noise gate and the compressor; mirrors LevelDetectMode in src/dsp_math/enums.py. */
export type DetectMode = 'RMS' | 'Peak';
/** How the echo canceller finds its delay; mirrors AecDelayMode in src/dsp_nodes/aec/enums.py. */
export type EchoDelayMode = 'auto' | 'manual';
/** How fast the limiter reacts; mirrors LimiterReactionMode in src/dsp_nodes/limiter/enums.py. */
export type LimiterReactionMode = 'fast' | 'smooth';
