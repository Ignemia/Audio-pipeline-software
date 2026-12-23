# Formant Activation VAD Node (FP #1)

Status: **v4.0, approved 2026-12-21.** Five formants and 16 bands. Steps I1 to I5 and I5b are done; the five formant outputs (I6) are next. Until a trained model ships, the node passes audio through unchanged.

Issue: [#1](https://github.com/Ignemia/Audio-pipeline-software/issues/1). Companion: [`fp1_formant_vad_training_plan.md`](./fp1_formant_vad_training_plan.md). Interactive view: docs deck, milestone M13, Plan tab.

A new, separate pipeline node. It takes one input stream, passes speech through its main output like the Speech Gate does today, and offers five optional outputs that carry the speaker's first to fifth formant ranges. One tiny recurrent network, evolved with NEAT, produces those bands, decides when the gate opens and says whether a voice speaks, whispers or sings. Further tiny networks recognise sounds such as laughing, each with its own let-through switch. Voices are remembered as profiles, and a tabbed settings page includes a live view of the network.

## What it does

```
                         +-> main output       the voice, or silence (same behaviour as the Speech Gate)
input -> Formant         +-> formant 1 output  optional
         activation VAD  +-> formant 2 output  optional
                         +-> formant 3 output  optional
                         +-> formant 4 output  optional, off until a model drives it
                         +-> formant 5 output  optional, off until a model drives it
```

The network decides fourteen things every 20 ms:

| Output | Meaning | Limits |
| :--- | :--- | :--- |
| Open | Is this a voice? Opens or closes **all six** outputs | yes / no |
| Speech, Whisper, Singing | What kind of voice it is; only counts while Open is on | yes / no each, the clearest one wins |
| First formant base, range | Lower edge and width of the first band | 150-700 Hz, 150-900 Hz wide |
| Second formant base, range | same for the second | 600-1800 Hz, 300-1600 Hz wide |
| Third formant base, range | same for the third | 1500-3000 Hz, 300-1500 Hz wide |
| Fourth formant base, range | same for the fourth | 2600-4200 Hz, 300-1500 Hz wide |
| Fifth formant base, range | same for the fifth | 3400-5000 Hz, 300-1800 Hz wide, never above 6000 Hz |

The bands adapt to whoever is speaking. They learn only during speech, hold still in pauses, and start from an average voice.

## Settings page

The node gets its own tabbed settings page, because it has far more options than other nodes. Each tab has a Basic and an Advanced view.

| Tab | Basic | Advanced adds |
| :--- | :--- | :--- |
| **Activation** | preset, sensitivity, minimum level, close delay, lookahead, live meter | thresholds, onset, hold, fades, fail behaviour |
| **Sounds** | one switch per sound, and a light when it is heard | sensitivity for sounds |
| **Voices** | saved voices, add a voice, which one is active now | keep learning, lock a voice, match confidence |
| **Formants** | live view of the five bands over the spectrum, which outputs are connected | base and range values, adaptation speed, reset |
| **Network** | live picture of the network | weights, values per neuron, model details, pause |

### Network tab

- Shows what goes in (the 16 band levels), every neuron and link, and what comes out (open, three kinds of voice, five bases, five ranges).
- Links are drawn thicker for stronger weights and coloured by sign. Links back in time are drawn as loops. Neurons light up with their current value.
- Selecting a neuron shows its inputs, weights, time constant and recent values. The sound networks can be selected from a list.
- Pause freezes the picture for a closer look.
- Values are only recorded while the tab is open, and never affect the audio.

## Sounds

Every sound has its own switch. **On:** the sound opens the gate. **Off:** it stays closed. Speech always wins, so talking while laughing is never cut off.

| Switch | Default | Opens formant outputs | Free training clips | |
| :--- | :-: | :-: | :-: | :--- |
| Laughing | on | yes | 738 | your list |
| Crying | on | yes | 81 | your list; few clips |
| Clapping | on | no | 356 (+307 applause) | your list |
| Singing | on | yes | 351 | the Speech Gate already has a singing switch |
| Shouting, cheering, screaming | on | yes | 181 to 218 each | reactions while gaming or streaming |
| Gasping and sighing | on | yes | 56 and 62 | acting; few clips |
| Finger snapping | on | no | 112 | |
| Throat clearing | on | no | about 50, some mixed with coughs | often a signal such as "I disagree, listen to me" (D22) |
| Coughing and sneezing | off | no | 239 and 60 | your decision |
| Burping | off | no | 207 | your decision |
| *Raspberries* | later | no | almost none | your list; needs samples |
| *Whistling, humming, beatboxing* | later | | almost none | needs samples |

Noise suppressors are known to remove laughter: one [user guide](https://www.arthurtully.com/blog/obs-noise-suppression-guide) tells streamers to switch Krisp off for that reason. The wider list follows the categories of published collections of nonverbal sounds. Musical instruments and pets have plenty of clips too and could be added later.

## Voices

- **First use:** the node starts with an average voice and settles on yours within seconds. The result is saved.
- **After a restart** it continues with the last voice. Nothing has to be learned again.
- **Several voices:** press "Add a voice", speak in that voice for about 20 seconds and name it. Voice actors can add one per character.
- **While speaking,** the node picks the closest saved voice and glides to its bands. An unknown voice is learned slowly, as on first use.

**How fast is that?** A first test without any training used 16 people who each spoke in four voices (normal, high, low, whisper):

| Speech heard | Right voice picked (guessing: 25 %) |
| :--- | :-: |
| 0.25 s | 55 % |
| 0.5 s | 61 % |
| 1 s | 69 % (whisper 88 %, high voice 84 %, normal 55 %, low 54 %) |
| 2 s | 79 % |

This test used the first 12 bands and is repeated with 16 for gate V. Pitch added almost nothing, so it is not used. Most mistakes were between normal and low, where these speakers hardly changed their pitch (181 against 170 Hz). Voice actors probably separate their characters more, but that is not tested. **Expect about a second, not an instant switch.** Until a voice is recognised, the previous bands stay active.

## How it works

```
input -> 16 kHz -> 32 ms window every 20 ms -> 16 bands, cubed averages, minus each band's noise floor
      -> main network -> open + speech, whisper, singing + 5 bases + 5 ranges
      -> one small network per sound -> your switches -> open or closed
      -> voice fingerprint -> closest saved voice -> starting point for the bands

input -> lookahead delay -> gate gain ------------------------> main output
                         -> band-pass (base, range) x gain ---> formant 1 to 5 outputs
```

**Band value**, for the 10 magnitudes `m` of a band: `L = log(cbrt(mean(m^3)) + 1e-7)`, smoothed over 3 hops. The network receives `L - floor`, where `floor` is the band's minimum over the last 1.5 to 3 s.

**Network**, for each node `j`, layer by layer: `s_j += leak_j * (tanh(b_j + sum(w_ji * x_i)) - s_j)`. Links from earlier layers use this hop's values. All other links use the previous hop's values, which gives the network its memory. A node may also have a hold gate and a reset gate (schema 2, see `fp1_gated_neurons_plan.md`): `hold = sigmoid(-logit(leak_j) + sum(h_ji * x_i))`, `reset = sigmoid(r_j + sum(g_ji * x_i))`, `s_j = hold * s_j + (1 - hold) * tanh(b_j + sum of present links + reset * sum of past links)`. Without gate weights that is the formula above.

**Outputs.** The fourteen output nodes of the main network give `y` in (-1, 1). Open and the three kinds are `sigmoid(4 * y)`. A new kind is taken over when it has been the clearest one, above 0.5, for 200 ms; right after opening it counts at once. Each base and range is `low * (high / low) ^ ((y + 1) / 2)` within the limits above.

**All six outputs share one delay**, so they stay in step with each other.

## Biggest piece of work: branching

The pipeline currently processes every connected node one after another, whatever the cables look like. A formant output sent to its own effect needs real branches, so step I1 adds them. It is useful beyond this node, for example for the planned dual-microphone filter.

| Situation | After step I1 |
| :--- | :--- |
| Plain chain (everything today) | Same code path, bit-exact output |
| One output feeding several nodes | Each branch is processed on its own |
| Several cables into one input | Aligned in time, then added |
| Saved settings | Load as before. Cables without a port mean the main output, so no settings version change is needed |

## Patents: what this is about

You asked for more information, so this is a plain summary, not legal advice.

- **What exists:** two US patents of Analog Devices, listed as active, the first until 2035. The first covers a detector that says "voice" when two formant bands are active **and** a third band is quiet. The second covers comparing the peaks and quiet periods of two formant bands with thresholds.
- **Why it could matter:** the original wording of issue #1 ("enough activation in the formant bands means speech") is close to that. Distributing something a patent covers can bring claims even if it was developed independently and is free.
- **Why it may not matter:** this design has no such rule. A trained network with memory weighs 16 bands together. Only the US patents were looked at, and only in the versions on Google Patents.
- **What a patent lawyer would need:** this plan, the finished network, where the software will be distributed, and whether it will ever be sold.
- **When:** not needed for work on the experimental branch. The question comes back when merging towards `main` (O1).

## Safety

Buffers and delays are sized when cables change, never during a block. A bad model or profile file can only cause an error message and the configured fail behaviour.

## Steps

| Step | Work | Tests | Done when |
| :-: | :--- | :--- | :--- |
| I1 | Real branching in the graph: output ports, stream summing, latency alignment | FP1-I-01, FP1-I-02, FP1-I-03, FP1-I-04 | pytest tests/test_dsp_graph tests/test_golden -q |
| I2 | Move the shared gate parts to voice_gate_common; Speech Gate behaves identically | FP1-I-05 | all existing speech gate tests pass unchanged |
| I3 | Band analyzer and gliding band-pass filter | FP1-I-06, FP1-I-07, FP1-I-08 | pytest tests/test_dsp_math -q |
| I4 | Network, model file and detector (tested with a small hand-made model); training can start after this | FP1-I-09, FP1-I-10, FP1-I-11 | pytest tests/test_dsp -q |
| I5 | The node with its main output, settings and catalog entry | FP1-I-12, FP1-I-13 | pytest tests/test_dsp tests/test_config tests/smoke -q |
| I5b | Widen the done parts to five formants and 16 bands: port roles, analyzer, network outputs and limits, profiles | FP1-I-06, FP1-I-09, FP1-I-11 | full test suite; plain chains stay bit-exact |
| I6 | The five formant outputs | FP1-I-14, FP1-I-15, FP1-I-16 | pytest tests/test_dsp tests/integration -q |
| I6b | Sound recognition and the let-through switches | FP1-I-20, FP1-I-21 | pytest tests/test_dsp tests/test_config -q |
| I6c | Voice profiles: remember, enrol, recognise, save | FP1-I-22, FP1-I-23, FP1-I-24 | pytest tests/test_dsp tests/test_config tests/test_api -q |
| I7a | Webapp: tabs for node settings, node card with five extra pins, saving of cable ports | FP1-I-17 | check:standards, typecheck, build |
| I7b | Webapp: the tabs Activation, Sounds, Voices and Formants | none | check:standards, typecheck, build |
| I7c | Webapp: the Network tab with the live network view | FP1-I-25 | check:standards, typecheck, build |
| I8 | After training gate A: ship the trained model through Git LFS; documentation sync and manual tests | FP1-I-18, FP1-I-19 | full gate and docs_extractor --verify |
| I9 | Default chain: only after training gate B and a separate approval | none | pytest -q |

## Decisions

- **D1**: Separate node named 'Formant activation VAD' (your decision). It replaces the v1.0 idea of a detector inside the Speech Gate. The Speech Gate, Silero and its fallback stay as they are.
- **D2**: Base is the lower edge of a formant's band in Hz, range is its width: the band runs from base to base + range.
- **D3**: Open is one yes/no for all six outputs. The network gives a value from 0 to 1, and the usual sensitivity, hold and hysteresis turn it into a steady yes or no.
- **D4**: A formant output is active when a cable is connected to it. Without a cable it costs nothing, so no extra switch is needed.
- **D5**: Real branching is built first. Today the pipeline runs all nodes in one line whatever the cables say. Plain chains keep the old code path and must stay bit-exact. A saved graph that already branches will sound different, because its branches will finally be separate.
- **D6**: Streams from different branches are aligned in time before they are added. Otherwise the sum would sound hollow.
- **D7**: Detection runs directly in the DSP thread: about 0.04 ms per hop in a prototype. If the time test fails on the slowest PC, it moves to a worker thread like the Speech Gate's.
- **D8**: The five streams overlap and do not add up to the original voice. They are meant for effects, not for splitting and rejoining the voice unchanged.
- **D9**: Listening to a single node on the canvas plays its main output. Listening to one formant output is a later addition.
- **D10**: Each sound has its own tiny network instead of extra outputs on the main one. Singing is the exception since D26. A sound can be added or left out without touching the others, and learning laughter cannot make speech detection worse.
- **D11**: A switch that is on lets the sound through. A switch that is off keeps the gate closed for it, unless speech is clearly stronger. So a laugh in the middle of a sentence never cuts off the words.
- **D12**: The push-to-talk key follows the main output. If laughing is let through, the key is held too; otherwise nobody would hear it.
- **D13**: This recognises sounds, not moods. It does not guess whether someone is happy or sad.
- **D14**: The bands adapt slowly and are kept (your decision). Everything learned is saved and loaded at start, so nobody has to teach the node twice.
- **D15**: Several voices can be saved as profiles. Recognition only chooses which bands to use. It never decides whether the gate opens, so a wrong guess can affect the formant outputs but never cuts off speech.
- **D16**: A profile holds numbers, not recordings: five bands and a short description of the voice. It stays on the computer and is left out of settings export unless you choose to include it.
- **D17**: Recognition needs about a second of speech, see section 'Voices'. For faster changes a voice can also be chosen by hand in the Voices tab.
- **D18**: Tabs are built as a reusable part, but only this node uses them for now. Basic and Advanced work inside each tab.
- **D19**: The guided setup and post-training on a user's voice are not part of this plan (your decision). They become their own feature proposal, because that setup will configure the whole chain. This node only has to accept saved voice profiles, which it does through IVoiceProfileHost.
- **D20**: The work goes into the experimental branch. The model file goes through Git LFS, as you suggested. If someone clones without LFS, the node says so and follows its fail setting. The file is only a few kilobytes, so plain Git would also work.
- **D21**: Raspberries, whistling, humming and beatboxing are planned but have no switch yet, because there are too few usable samples. Collecting samples from people is a later task (BACKLOG.md).
- **O1**: OPEN, ask again when merging: patents. Analog Devices holds US 10,360,926 and US 10,964,339 on detectors that require activity in two formant bands. The section 'Patents' explains what this means.
- **D23**: Five formants instead of three (your decision, 2026-12-21). Four input bands of 500 Hz are added from 3500 to 5500 Hz, because your 12 bands stop below the fourth formant. The added bands and limits are proposals.
- **D24**: A microphone or call link with no sound above 4 kHz leaves formant outputs 4 and 5 silent. The main output must work the same there, and training includes such audio.
- **D25**: Outputs 4 and 5 are off by default (your decision). The node offers them only when the loaded model drives them and they passed gate F. The network always has 14 outputs and 16 inputs, so no later format change is needed.
- **D26**: The network itself says whether a voice speaks, whispers or sings (your decision, 2026-12-23), because equaliser, limiter and compressor may later depend on it. That use gets its own plan. The node reports the kind as `voice_kind`; no separate network for singing is needed, and the switch "Let singing through" will use this kind. Plan: `fp1_voice_kinds_plan.md`.
- **D22**: Coughing/sneezing and burping are off by default (your decision). Throat clearing gets its own switch, on by default, because people use it as a signal. It sounds much like coughing and there are few clips, so if the two cannot be told apart (gate E), throat clearing joins the coughing switch.

## Classes

| Class | Kind | Change | File |
| :--- | :--- | :--- | :--- |
| `OutputPortRole` | enum | new | `src/dsp_core/enums.py` |
| `IMultiOutputNode` | interface | new | `src/dsp_core/i_multi_output_node/i_multi_output_node.py` |
| `ILatencyReportingNode` | interface | new | `src/dsp_core/i_latency_reporting_node/i_latency_reporting_node.py` |
| `GraphEdge` | class | edit | `src/dsp_graph/graph_edge/graph_edge.py` |
| `CompiledExecutionPlan` | class | edit | `src/dsp_graph/compiled_execution_plan/compiled_execution_plan.py` |
| `GraphBlockExecutor` | class | new | `src/dsp_graph/graph_block_executor/graph_block_executor.py` |
| `PathDelayAligner` | class | new | `src/dsp_graph/path_delay_aligner/path_delay_aligner.py` |
| `AudioPipelineService` | class | edit | `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py` |
| `GateFadeEnvelope` | class | edit | `src/dsp_nodes/voice_gate_common/gate_fade_envelope/gate_fade_envelope.py` |
| `SpeechGateStateMachine` | class | edit | `src/dsp_nodes/voice_gate_common/speech_gate_state_machine/speech_gate_state_machine.py` |
| `SpeechProbabilitySmoother` | class | edit | `src/dsp_nodes/voice_gate_common/speech_probability_smoother/speech_probability_smoother.py` |
| `SpeechLevelGate` | class | edit | `src/dsp_nodes/voice_gate_common/speech_level_gate/speech_level_gate.py` |
| `SpeechGateEventRing` | class | edit | `src/dsp_nodes/voice_gate_common/speech_gate_event_ring/speech_gate_event_ring.py` |
| `VadEdgePublisher` | class | edit | `src/dsp_nodes/voice_gate_common/vad_edge_publisher/vad_edge_publisher.py` |
| `VoiceGateConstants` | constants | new | `src/dsp_nodes/voice_gate_common/voice_gate_constants/voice_gate_constants.py` |
| `SpeechGateNode` | class | edit | `src/dsp_nodes/speech_gate/speech_gate_node/speech_gate_node.py` |
| `FormantBandConstants` | constants | new | `src/dsp_math/formant_band_constants/formant_band_constants.py` |
| `FormantBandAnalyzer` | class | new | `src/dsp_math/formant_band_analyzer/formant_band_analyzer.py` |
| `LowPassSosDesigner` | class | new | `src/dsp_math/low_pass_sos_designer/low_pass_sos_designer.py` |
| `SmoothedBandPassFilter` | class | new | `src/dsp_math/smoothed_band_pass_filter/smoothed_band_pass_filter.py` |
| `VocalEventId` | enum | new | `src/dsp_nodes/formant_vad/enums.py` |
| `VocalEventDetector` | class | new | `src/dsp_nodes/formant_vad/vocal_event_detector/vocal_event_detector.py` |
| `ActivationPolicy` | class | new | `src/dsp_nodes/formant_vad/activation_policy/activation_policy.py` |
| `SpeechNetwork` | interface | new | `src/dsp_nodes/formant_vad/speech_network/speech_network.py` |
| `SpeechNetworkWeights` | class | new | `src/dsp_nodes/formant_vad/speech_network_weights/speech_network_weights.py` |
| `EvolvedSpeechNetwork` | class | new | `src/dsp_nodes/formant_vad/evolved_speech_network/evolved_speech_network.py` |
| `FormantDecision` | class | new | `src/dsp_nodes/formant_vad/formant_decision/formant_decision.py` |
| `FormantDetector` | class | new | `src/dsp_nodes/formant_vad/formant_detector/formant_detector.py` |
| `FormantBandTracker` | class | new | `src/dsp_nodes/formant_vad/formant_band_tracker/formant_band_tracker.py` |
| `VoiceProfile` | class | new | `src/dsp_core/voice_profile/voice_profile.py` |
| `IVoiceProfileHost` | interface | new | `src/dsp_core/i_voice_profile_host/i_voice_profile_host.py` |
| `VoiceFingerprint` | class | new | `src/dsp_nodes/formant_vad/voice_fingerprint/voice_fingerprint.py` |
| `VoiceProfileMatcher` | class | new | `src/dsp_nodes/formant_vad/voice_profile_matcher/voice_profile_matcher.py` |
| `VoiceProfileStore` | class | new | `src/config/voice_profile_store/voice_profile_store.py` |
| `VoiceProfileController` | class | new | `src/api/voice_profile_controller/voice_profile_controller.py` |
| `INetworkInspectable` | interface | new | `src/dsp_core/i_network_inspectable/i_network_inspectable.py` |
| `NetworkViewController` | class | new | `src/api/network_view_controller/network_view_controller.py` |
| `FormantStreamSplitter` | class | new | `src/dsp_nodes/formant_vad/formant_stream_splitter/formant_stream_splitter.py` |
| `FormantVadConstants` | constants | new | `src/dsp_nodes/formant_vad/formant_vad_constants/formant_vad_constants.py` |
| `FormantVadParamKeys` | constants | new | `src/dsp_nodes/formant_vad/formant_vad_param_keys/formant_vad_param_keys.py` |
| `FormantVadTelemetryKeys` | constants | new | `src/dsp_nodes/formant_vad/formant_vad_telemetry_keys/formant_vad_telemetry_keys.py` |
| `VoiceGateParameterConfig` | class | new | `src/dsp_nodes/voice_gate_common/voice_gate_parameter_config/voice_gate_parameter_config.py` |
| `FormantDecisionEngine` | class | new | `src/dsp_nodes/formant_vad/formant_decision_engine/formant_decision_engine.py` |
| `FormantVadNode` | class | new | `src/dsp_nodes/formant_vad/formant_vad_node/formant_vad_node.py` |
| `NodeIds` | constants | edit | `src/dsp_core/node_ids/node_ids.py` |
| `DefaultNodeCatalog` | class | edit | `src/dsp_nodes/default_node_catalog/default_node_catalog.py` |

```mermaid
classDiagram
  IMultiOutputNode <|.. FormantVadNode
  FormantVadNode *-- FormantDecisionEngine
  FormantDecisionEngine *-- FormantDetector
  FormantVadNode *-- FormantBandTracker
  FormantVadNode *-- FormantStreamSplitter
  FormantVadNode *-- VocalEventDetector
  FormantVadNode *-- ActivationPolicy
  VocalEventDetector *-- SpeechNetwork
  IVoiceProfileHost <|.. FormantVadNode
  INetworkInspectable <|.. FormantVadNode
  FormantVadNode *-- VoiceFingerprint
  FormantVadNode *-- VoiceProfileMatcher
  VoiceProfileMatcher ..> VoiceProfile
  VoiceProfileStore ..> VoiceProfile
  VoiceProfileController *-- VoiceProfileStore
  VoiceProfileController ..> IVoiceProfileHost
  NetworkViewController ..> INetworkInspectable
  VocalEventDetector ..> VocalEventId
  ActivationPolicy ..> VocalEventId
  FormantVadNode *-- VoiceGateParameterConfig
  FormantDecisionEngine *-- SpeechGateStateMachine
  FormantDecisionEngine *-- SpeechProbabilitySmoother
  FormantDecisionEngine *-- SpeechLevelGate
  FormantVadNode *-- GateFadeEnvelope
  FormantVadNode *-- VadEdgePublisher
  FormantDetector *-- FormantBandAnalyzer
  FormantDetector *-- SpeechNetwork
  FormantDetector ..> FormantDecision
  SpeechNetwork <|.. EvolvedSpeechNetwork
  EvolvedSpeechNetwork ..> SpeechNetworkWeights
  FormantStreamSplitter *-- SmoothedBandPassFilter
  SmoothedBandPassFilter ..> LowPassSosDesigner
  FormantBandAnalyzer ..> FormantBandConstants
  SpeechGateNode *-- GateFadeEnvelope
  AudioPipelineService *-- GraphBlockExecutor
  GraphBlockExecutor *-- PathDelayAligner
  PathDelayAligner ..> ILatencyReportingNode
  GraphBlockExecutor ..> IMultiOutputNode
  GraphBlockExecutor ..> CompiledExecutionPlan
  GraphEdge ..> OutputPortRole
  DefaultNodeCatalog ..> FormantVadNode
```

## Signatures

### `OutputPortRole` (new)

MAIN and FORMANT_1 to FORMANT_5 ("main", "formant_1", ...).

### `IMultiOutputNode` (new)

Capability of a node with extra outputs besides its main one.

- `m_get_extra_output_ports() -> tuple[OutputPortRole, ...]`: Ports this node offers.
- `m_set_active_ports(ports: frozenset[OutputPortRole]) -> bool`: Tells the node which ports have a cable; the others cost nothing.
- `m_get_port_buffer(port: OutputPortRole, count: int) -> np.ndarray`: The port's samples for the block just processed.

### `ILatencyReportingNode` (new)

Capability of a node with lookahead. Added in step I1: the four nodes with a delay now declare it, so branches can be aligned.

- `m_get_latency_samples() -> int`: How far the output lags the input while the node is active.

### `GraphEdge` (edit)

Gains a source port. Old saved cables have none and mean MAIN.

- `m_get_source_port() -> OutputPortRole`: Return the port the cable starts from.

### `CompiledExecutionPlan` (edit)

Knows whether the graph is one plain line.

- `m_is_serial() -> bool`: True when every node has at most one main input and one consumer, and no extra port is used.

### `GraphBlockExecutor` (new)

Runs a branching graph: each node gets the sum of the streams its cables bring.

- `m_prepare(plan: CompiledExecutionPlan, sample_rate: int, block_size: int) -> bool`: Size buffers and alignment delays once per plan, not per block.
- `m_run(raw_input: np.ndarray, plan: CompiledExecutionPlan, tap: IAudioTapSink | None) -> np.ndarray`: Process one block and return the output node's stream.

### `PathDelayAligner` (new)

Delays the faster branches where streams meet, so they add up in time.

- `m_configure(plan: CompiledExecutionPlan, sample_rate: int) -> bool`: Prepare a delay for every cable into a merging input.
- `m_update_delays() -> bool`: Once per block: follow latency changes such as a moved lookahead slider.
- `m_align(edge: GraphEdge, source: np.ndarray, out: np.ndarray) -> bool`: Write the delayed stream of one cable.

### `AudioPipelineService` (edit)

Plain lines keep today's code path; branching graphs use GraphBlockExecutor.

### `GateFadeEnvelope` (edit)

Moved unchanged from speech_gate so both nodes share it.

### `SpeechGateStateMachine` (edit)

Moved unchanged.

### `SpeechProbabilitySmoother` (edit)

Moved unchanged.

### `SpeechLevelGate` (edit)

Moved; reads its constants from VoiceGateConstants.

### `SpeechGateEventRing` (edit)

Moved; reads its constants from VoiceGateConstants.

### `VadEdgePublisher` (edit)

Moved unchanged; feeds the push-to-talk hook.

### `VoiceGateConstants` (new)

The level and event-ring constants both nodes use. SpeechGateConstants keeps its names and takes the values from here.

### `SpeechGateNode` (edit)

Only imports change. Behaviour and parameters stay the same.

### `FormantBandConstants` (new)

Analysis geometry shared by the app and the training tools.

- `SAMPLE_RATE: int = 16000`
- `HOP_SAMPLES: int = 320`
- `FRAME_SAMPLES: int = 512`
- `FFT_SIZE: int = 2048`
- `POINTS_PER_BAND: int = 10`
- `MEAN_POWER: float = 3.0`
- `LOG_EPS: float = 1e-7`
- `SMOOTH_HOPS: int = 3`
- `FLOOR_SUB_WINDOW_HOPS: int = 75`
- `BAND_EDGES_HZ: tuple = 100-200, 200-300, 300-400, 400-500; 800-1200, 1200-1600, 1600-2000, 2000-2500; 2500-2750, 2750-3000, 3000-3250, 3250-3500; new: 3500-4000, 4000-4500, 4500-5000, 5000-5500`

### `FormantBandAnalyzer` (new)

One 512-sample frame in, 16 values out: how far each band is above its own tracked floor.

- `m_process_into(frame: np.ndarray, out: np.ndarray) -> bool`: Write the 16 floor-relative log band levels; False on bad input.
- `m_get_band_count() -> int`: Return 16.
- `m_reset() -> bool`: Forget the floor and the smoothing history.

### `LowPassSosDesigner` (new)

Low-pass counterpart of HighPassSosDesigner.

- `s_BuildSosMatrixInto(cutoff_hz: float, sample_rate: int, dst_sos: np.ndarray) -> bool`: Write an order-4 Butterworth low-pass in place.

### `SmoothedBandPassFilter` (new)

Order-4 high-pass plus order-4 low-pass whose edges glide without clicks, as SmoothedHighPassCascade does.

- `m_set_band(low_hz: float, high_hz: float, immediate: bool) -> bool`: New target edges; changes under 2 % are ignored.
- `m_process_into(src: np.ndarray, dst: np.ndarray, count: int) -> int`: Filter one block.
- `m_reset() -> bool`: Clear the filter state.

### `VocalEventId` (new)

LAUGHING, CRYING, SINGING, SHOUTING, GASPING, CLAPPING, SNAPPING, THROAT_CLEARING, COUGHING, BURPING; later RASPBERRY, WHISTLING, HUMMING, BEATBOXING.

### `VocalEventDetector` (new)

Runs one tiny network per sound on the same features and keeps a steady yes or no for each. Sounds without a shipped network are reported as unavailable.

- `m_update(features: np.ndarray) -> bool`: Advance one hop.
- `m_get_probability(event: VocalEventId) -> float`: How sure the network is, 0 to 1.
- `m_is_active(event: VocalEventId) -> bool`: Steady decision with its own hold time.
- `m_reset() -> bool`: Clear all state.

### `ActivationPolicy` (new)

Combines speech, recognised sounds and the user's switches into one open or closed.

- `m_configure(allowed: frozenset[VocalEventId], event_sensitivity: float) -> bool`: Store the switches.
- `m_decide(speech_probability: float, events: VocalEventDetector) -> float`: The probability handed to the gate: speech, raised by an allowed sound or suppressed by a blocked one.
- `m_streams_open() -> bool`: Whether the formant outputs may open: speech and voiced sounds (laughing, crying, singing, shouting, gasping).

### `SpeechNetwork` (new)

A network with memory: features in, control values out (11 for speech and formants, 1 per sound).

- `m_step_into(features: np.ndarray, out: np.ndarray) -> bool`: Advance one hop; write one value in (-1, 1) per output.
- `m_get_output_count() -> int`: Number of outputs.
- `m_get_weight_count() -> int`: Number of trained values.
- `m_reset() -> bool`: Clear the recurrent state.

### `SpeechNetworkWeights` (new)

One validated network. The model file holds the main one and one per sound.

- `m_mean: np.ndarray`
- `m_std: np.ndarray`
- `m_layers: np.ndarray (layer of every node, outputs last)`
- `m_weights: np.ndarray (nodes, inputs + nodes; 0 = no link)`
- `m_bias: np.ndarray`
- `m_leak: np.ndarray (1 / time constant)`
- `m_metadata: dict[str, str] (run id, data licences, date)`
- `s_FromDict(raw: dict[str, object]) -> ServiceResult[SpeechNetworkWeights]`: Check schema, shapes, finite values and size limits.
- `m_to_dict() -> dict[str, object]`: Serialise for the exporter.

### `EvolvedSpeechNetwork` (new)

Runs a NEAT network: leaky tanh nodes, evaluated layer by layer.

- `m_step_into(features: np.ndarray, out: np.ndarray) -> bool`: Standardise, update every layer once, copy the outputs.
- `m_get_weight_count() -> int`: Return the number of trained values.
- `m_reset() -> bool`: Zero all node states.

### `FormantDecision` (new)

The fourteen network outputs in real units.

- `m_open_probability: float (0 to 1)`
- `m_kind_probabilities: np.ndarray (speech, whisper, singing)`
- `m_base_hz: np.ndarray (5 lower edges)`
- `m_range_hz: np.ndarray (5 widths)`
- `m_update(raw: np.ndarray) -> bool`: Map 14 raw values to probabilities and to Hz, inside the limits.
- `m_close() -> bool`: No voice and no kind; the bands stay.

### `FormantDetector` (new)

Input audio to decisions: 16 kHz resampling, 20 ms hops, analyzer, network.

- `m_load(model_path: str) -> ServiceResult[bool]`: Read and validate the model file.
- `m_configure(sample_rate: int) -> bool`: Set the host rate.
- `m_run(audio: np.ndarray, count: int) -> int`: Process a block; return the number of finished hops.
- `m_get_decision(hop_index: int) -> FormantDecision`: Decision of one of those hops.
- `m_get_features(hop_index: int) -> np.ndarray`: Its 16 band levels, for the sound networks and voice profiles.
- `m_is_ready() -> bool`: True once a model is loaded.
- `m_reset() -> bool`: Clear all state.

### `FormantBandTracker` (new)

Keeps the five bands steady: learns slowly and only during speech, holds them in pauses, jumps to a saved voice when one is recognised.

- `m_update(decision: FormantDecision, active: bool) -> bool`: Move towards the network's bands while speech is active.
- `m_get_edges_hz(formant: int) -> tuple[float, float]`: Lower and upper edge of formant 0 to 4.
- `m_load_profile(profile: VoiceProfile) -> bool`: Glide to a saved voice within 50 ms.
- `m_reset() -> bool`: Return to the last voice, or the average voice when none is saved.

### `VoiceProfile` (new)

One remembered voice: numbers only, never audio.

- `m_profile_id: str`
- `m_name: str`
- `m_base_hz / m_range_hz: tuple[float, ...] (five)`
- `m_fingerprint_mean / m_fingerprint_spread: tuple[float, ...] (16 band shapes and their spread)`
- `m_seconds_heard: float`
- `m_locked: bool`
- `m_to_dict() -> dict[str, object]`: Serialise.
- `s_FromDict(raw: dict[str, object]) -> ServiceResult[VoiceProfile]`: Validate and load.

### `IVoiceProfileHost` (new)

Capability of a node that uses voice profiles.

- `m_set_profiles(profiles: tuple[VoiceProfile, ...]) -> bool`: Install the saved voices, at start-up or after a change.
- `m_start_enrolment(name: str, seconds: float) -> ServiceResult[bool]`: Listen to a new voice.
- `m_consume_enrolment() -> VoiceProfile | None`: The finished profile, once.
- `m_get_learned_profiles() -> tuple[VoiceProfile, ...]`: Profiles with what was learned while running, for saving.

### `VoiceFingerprint` (new)

Running statistics of the voice over the last second of speech.

- `m_update(features: np.ndarray) -> bool`: Add one speech hop.
- `m_get() -> np.ndarray`: The current fingerprint.
- `m_reset() -> bool`: Start over, for example after a pause.

### `VoiceProfileMatcher` (new)

Finds the saved voice closest to the current fingerprint; switches only when clearly better.

- `m_set_profiles(profiles: tuple[VoiceProfile, ...]) -> bool`: Install the candidates.
- `m_match(fingerprint: np.ndarray, seconds: float) -> int`: Index of the voice, or -1 for an unknown one.
- `m_get_confidence() -> float`: 0 to 1, shown in the Voices tab.

### `VoiceProfileStore` (new)

Saves profiles in voice_profiles.json beside the settings, with atomic writes.

- `m_load() -> ServiceResult[tuple[VoiceProfile, ...]]`: Read; a broken file is set aside, not deleted.
- `m_save(profiles: tuple[VoiceProfile, ...]) -> ServiceResult[bool]`: Write.

### `VoiceProfileController` (new)

List, add, rename, lock and delete voices.

- `m_list() -> ServiceResult[list[dict[str, object]]]`: GET /api/voices
- `m_enrol(body: dict[str, object]) -> ServiceResult[bool]`: POST /api/voices
- `m_update(profile_id: str, body: dict[str, object]) -> ServiceResult[bool]`: PUT /api/voices/<id>
- `m_delete(profile_id: str) -> ServiceResult[bool]`: DELETE /api/voices/<id>

### `INetworkInspectable` (new)

Capability of a node whose network can be shown live.

- `m_get_network_layout() -> dict[str, object]`: Neurons, layers, links, weights and the names of inputs and outputs.
- `m_set_inspection(enabled: bool) -> bool`: Record neuron values only while somebody is watching.
- `m_get_network_values() -> np.ndarray`: Latest value of every input and neuron.

### `NetworkViewController` (new)

Serves the network layout once and its live values while the tab is open.

- `m_get_layout(node_id: str) -> ServiceResult[dict[str, object]]`: GET /api/nodes/<id>/network
- `m_stream_values(node_id: str) -> ServiceResult[bool]`: Live values, at most 15 times per second.

### `FormantStreamSplitter` (new)

Filters the delayed audio into the active formant outputs and applies the gate.

- `m_set_active_ports(ports: frozenset[OutputPortRole]) -> bool`: Choose which streams are computed.
- `m_process(delayed: np.ndarray, gain: np.ndarray, tracker: FormantBandTracker, count: int) -> bool`: Fill the active stream buffers.
- `m_get_buffer(port: OutputPortRole, count: int) -> np.ndarray`: One stream; silence when inactive.

### `FormantVadConstants` (new)

Names, model limits and output ranges.

- `DEFAULT_NAME: str = "Formant activation VAD"`
- `MODEL_FILE_NAME: str = "formant_vad.json"`
- `SCHEMA_VERSION: int = 3` (older files had eleven outputs and are refused)
- `OUTPUT_COUNT: int = 14`
- `KIND_HOLD_MS: float = 200.0`
- `FORMANT_COUNT: int = 5`
- `EVENT_HOLD_MS: float = 300.0`
- `MAX_NODES: int = 64`
- `MAX_LAYERS: int = 21` (twenty hidden layers and the outputs)
- `MAX_FILE_BYTES: int = 262144`
- `BASE_LIMITS_HZ: tuple = (150, 700), (600, 1800), (1500, 3000), (2600, 4200), (3400, 5000)`
- `RANGE_LIMITS_HZ: tuple = (150, 900), (300, 1600), (300, 1500), (300, 1500), (300, 1800)`
- `MAX_EDGE_HZ: float = 6000.0`
- `BAND_SMOOTH_MS: float = 500.0`

### `FormantVadParamKeys` (new)

Same keys as the Speech Gate, without backend, modelPath and singingOpensGate, plus the sound switches.

- `LET_<SOUND>: str = "letLaughing", "letCrying", "letSinging", "letShouting", "letGasping", "letClapping", "letSnapping", "letThroatClearing", "letCoughing", "letBurping"`
- `EVENT_SENSITIVITY: str = "eventSensitivity"`
- `VOICE_MODE: str = "voiceMode" (auto, or one fixed profile)`
- `KEEP_LEARNING: str = "keepLearning"`

### `FormantVadTelemetryKeys` (new)

Speech Gate's keys plus the kind of voice, the five bases, five ranges and which sound was recognised.

### `VoiceGateParameterConfig` (new)

Ranges, checks, presets and sensitivity of every voice gate. Both nodes use it; the Speech Gate adds its detector choice in a subclass. Replaces the separate config and preset classes planned for this node.

- `s_Defaults() -> dict[str, object]`: Default values.
- `m_validate(key: str, value: object) -> ServiceResult[object]`: Check one value.
- `m_commit(key: str, value: object, params: dict[str, object]) -> bool`: Store a checked value, expanding presets and sensitivity.
- `m_get(key: str) -> float`: Read a numeric value.

### `FormantDecisionEngine` (new)

Detector, minimum level, smoothing and state machine: one steady open or closed. A detector crash is latched until the next reset.

- `m_run(audio: np.ndarray, count: int) -> int`: Process a block; returns the finished hops.
- `m_is_open() -> bool`: The steady decision.
- `m_get_voice_kind() -> VoiceKind`: The steady kind of voice; NONE while closed.
- `m_is_faulted() -> bool`: No model, or the detector crashed.

### `FormantVadNode` (new)

The node: one input, a gated main output, five optional formant outputs.

- `m_process_core(audio_buffer: np.ndarray) -> np.ndarray`: Delay, detect, decide, fade; return the main output and fill the active streams.
- `m_fault_fallback(audio_buffer: np.ndarray) -> np.ndarray`: Fail open or closed, as configured; formant streams go silent.
- `m_get_latency_samples() -> int`: The lookahead, equal for all six outputs.
- `m_get_extra_output_ports() -> tuple[OutputPortRole, ...]`: FORMANT_1 to FORMANT_5.
- `m_set_active_ports(ports: frozenset[OutputPortRole]) -> bool`: Forwarded to the splitter.
- `m_get_port_buffer(port: OutputPortRole, count: int) -> np.ndarray`: Forwarded to the splitter.
- `m_get_vad_snapshot / m_consume_vad_events / m_get_vad_status / ...IVoiceActivitySource`: Push-to-talk hook, same as the Speech Gate.
- `m_reset() -> bool`: Clear all state.

### `NodeIds` (edit)

Adds FORMANT_VAD = "formant_vad".

### `DefaultNodeCatalog` (edit)

Adds the node as optional: available from + Add Filter, not in the default chain.

## Tests (written before the code)

| Id | Test | Checks | Limit |
| :--- | :--- | :--- | :--- |
| FP1-I-01 | `tests/test_dsp_graph/test_graph_block_executor.py`: `test_serial_graph_is_byte_identical` | Every existing plain chain gives exactly today's output. | bit-exact |
| FP1-I-02 | `tests/test_dsp_graph/test_graph_block_executor.py`: `test_branches_are_separate_and_summed` | Two branches never process each other's audio, and their sum reaches the output; no node changes its input buffer. |  |
| FP1-I-03 | `tests/test_dsp_graph/test_path_delay_aligner.py`: `test_branches_with_different_latency_line_up` | A click split over a fast and a slow branch arrives as one click. | 0 samples |
| FP1-I-04 | `tests/test_api/test_graph_edge_source_port.py`: `test_source_port_round_trip` | Ports survive the API, saving, export and import. Files without a port load as MAIN. A port the node does not have is rejected. |  |
| FP1-I-05 | `tests/architecture/test_dependencies.py`: `existing rules with voice_gate_common added` | Only speech_gate and formant_vad may import the shared package. |  |
| FP1-I-06 | `tests/test_dsp_math/test_formant_band_analyzer.py`: `test_tone_raises_only_its_band` | A sine at each band centre gives that band the largest value; silence and NaN are handled. |  |
| FP1-I-07 | `tests/test_dsp_math/test_formant_band_analyzer.py`: `test_level_independent_and_causal` | 20 dB more input gives the same output; later samples never change earlier output. | 0.05 |
| FP1-I-08 | `tests/test_dsp_math/test_smoothed_band_pass_filter.py`: `test_edges_glide_without_clicks` | Static response is within limits; moving the edges on a tone adds no step or click. | see KD-021 limits |
| FP1-I-09 | `tests/test_dsp/test_evolved_speech_network.py`: `test_matches_hand_computed_network` | A small network with a loop and several outputs matches hand-computed values; reset repeats them. | 1e-6 |
| FP1-I-10 | `tests/test_dsp/test_speech_network_weights.py`: `test_rejects_bad_model_files` | Wrong schema, NaN, wrong shapes, too many nodes and oversized files give an error result, never an exception. |  |
| FP1-I-11 | `tests/test_dsp/test_formant_detector.py`: `test_outputs_stay_inside_limits` | Any network output gives a probability in 0 to 1 and bands inside the limits, below 6 kHz. |  |
| FP1-I-12 | `tests/test_dsp/test_formant_vad_node.py`: `test_main_output_matches_speech_gate` | Fed the same probabilities, the main output equals SpeechGateNode's. | 1e-6 |
| FP1-I-13 | `tests/test_dsp/test_formant_vad_node.py`: `test_missing_model_follows_fail_policy` | A missing or broken model fails open or closed as set, keeps the latency and reports the reason. |  |
| FP1-I-14 | `tests/test_dsp/test_formant_stream_splitter.py`: `test_streams_follow_gate_and_bands` | Closed gate: all streams silent. Open gate: a tone appears only in the stream whose band holds it. |  |
| FP1-I-15 | `tests/test_dsp/test_formant_band_tracker.py`: `test_learns_in_speech_holds_in_pauses` | Bands move only while speech is active and return to the average on reset. |  |
| FP1-I-16 | `tests/integration/test_formant_vad_branching.py`: `test_formant_branch_through_full_pipeline` | Main and formant branches run through real nodes, line up in time and reach the output. |  |
| FP1-I-17 | `tests/test_api/test_formant_vad_node_api.py`: `test_node_can_be_added_wired_and_saved` | Add the node, connect a formant output, restart, and find both again. |  |
| FP1-I-18 | `tests/test_dsp/test_formant_vad_realtime.py`: `test_hop_and_block_time` | p99 time per hop with all networks and voice matching, and per 512-sample block with all five streams active. | 0.5 ms and 1.5 ms |
| FP1-I-19 | `tests/test_dsp/test_formant_vad_node.py`: `test_shipped_model_on_repo_samples` | The shipped model passes the six repository clips and stays closed on synthetic knocks and key clicks. |  |
| FP1-I-20 | `tests/test_dsp/test_activation_policy.py`: `test_every_switch_combination` | Each sound with its switch on and off, alone and together with speech, gives the result in the table below; formant outputs open only for speech and voiced sounds. |  |
| FP1-I-21 | `tests/test_dsp/test_formant_vad_node.py`: `test_switches_are_saved_and_change_live` | All switches survive saving, export and import, and changing one while audio runs causes no click. |  |
| FP1-I-22 | `tests/test_dsp/test_voice_profile_matcher.py`: `test_switches_between_enrolled_voices` | Alternating voices are followed, an unknown voice gives -1, and borderline audio does not flip back and forth. |  |
| FP1-I-23 | `tests/test_config/test_voice_profile_store.py`: `test_survives_restart_and_damage` | Profiles load unchanged after a restart; a damaged file is set aside and reported; no audio is ever written. |  |
| FP1-I-24 | `tests/integration/test_voice_profiles_after_restart.py`: `test_first_words_use_the_saved_voice` | After a restart the first block already uses the last voice, and an enrolled second voice is picked up without new learning. |  |
| FP1-I-25 | `tests/test_api/test_network_view.py`: `test_layout_and_values_match_the_network` | Layout and values equal the running network; nothing is recorded when nobody watches; the audio is identical either way. |  |

## Sources

- [Feasibility study (issue #1)](../../docs/dsp_research/formant_voice_detection.md)
- Stanley & Miikkulainen 2002 (NEAT): <https://doi.org/10.1162/106365602320169811>
- Cohen et al. 2026 (recurrent, transformer and state-space detectors): <https://arxiv.org/abs/2609.11110>
- Dai et al. 2020 (formant tracking error of common tools): <https://www.isca-archive.org/interspeech_2020/dai20_interspeech.pdf>
- Deng et al. 2006 (hand-corrected formant database): <https://www.microsoft.com/en-us/research/wp-content/uploads/2006/05/2006-deng-icassp.pdf>
- Schiel & Zitzelsberger 2018 (formant trackers compared): <https://aclanthology.org/L18-1449.pdf>
- Gillick et al. 2021 (laughter detection): <https://people.ischool.berkeley.edu/~kimiko/papers/Gillick.2021.Interspeech.pdf>
- Nonverbal vocalization categories (NonverbalTTS 2025): <https://arxiv.org/abs/2507.13155>
- Noise suppressors removing laughter (user guide): <https://www.arthurtully.com/blog/obs-noise-suppression-guide>
- US 10,360,926 B2 (formant-band detector): <https://patents.google.com/patent/US10360926B2/en>
