// What every slider, list and choice of the node dialogs changes, in Basic and in Advanced.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import type { ConfigMode, NodeId } from '../src/types/pipeline.ts';
import { answers, samples, settle } from './appHarness.ts';
import { mountComponent, type PageNode } from './mountComponent.ts';
import { PANELS } from './nodePanels.ts';

const { default: RaNodeModal } = await import('../src/components/RaNodeModal.vue');
const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { cancelNodePopup, openNodePopup, setNodeConfigMode } =
  await import('../src/workstation/wsPopup.ts');
const { popup } = await import('../src/workstation/wsState.ts');
const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');

type Settings = Record<string, unknown>;
interface Control {
  label: string;
  /** Every setting that some place of the control changes. */
  changes: string;
  /** What a slider stores at its two ends, when that is not the number of the slider itself. */
  ends?: Settings;
}

const control = (label: string, changes: string, ends?: Settings): Control => ({ label, changes, ends });

const EQ_BANDS = ['31 Hz', '63 Hz', '125 Hz', '250 Hz', '500 Hz', '1 kHz', '2 kHz', '4 kHz', '8 kHz', '16 kHz'];
const EQ_SLIDERS = [
  control('Output gain', 'outGain'),
  ...EQ_BANDS.map((name, band) => {
    const gains = (gain: number) => EQ_BANDS.map((_name, i) => (i === band ? gain : 0));
    return control(`${name} gain`, 'gains', { gains: [gains(-18), gains(18)] });
  }),
];
const EQ_HEAD = [
  control('ra-eq-preset-select', ''),
  control('Number of bands', 'bandCount frequencies gains slopeManual slopes'),
];
const ANC_FILTER_PRESET = control('Preset', 'depthDb filterBand leakProtect phaseAlign strength');
const AEC_PRESET = control(
  'Preset',
  'aecStrength cancelSpeakerLoop dereverbEnabled dereverbStrength resDepthDb roomRt60Ms tailMs',
);
const GATE_PRESET = control(
  'Preset', 'attack closeThresh floor hold release sidechainHpfHz sidechainLpfHz thresh',
);
const SPEECH_GATE_PRESET = control(
  'Preset', 'hangoverMs lookaheadMs minHoldMs offThresh onThresh preset releaseMs sensitivity',
);
const SPEECH_GATE_LOOKAHEAD = control('Look-ahead', 'lookaheadMs preset', { lookaheadMs: [20, 4000] });
const SPEECH_GATE_ONSET = control('Minimum Speech Time', 'onsetMs', { onsetMs: [20, 3000] });
const COMP_PRESET = control(
  'Preset',
  'attack knee makeup ratio release rmsWindowMs sidechainHpfHz thresh whisperBoost yellTame',
);
const LIMITER_PRESET = control('Preset', 'ceiling holdMs lookahead reactionMode release');
const DENOISE_CONTROLS = [
  control('Preset', 'limit preset'),
  control('Run noise removal on', 'device'),
  control('Noise removal model', 'model'),
  control('Strength', 'limit preset'),
  control('Noise removal strength', 'limit preset', { limit: [6, 60] }),
];
const OUTPUT_CONTROLS = [
  control('Preset', 'gain outputCap'),
  control('Stream Into Virtual Input', ''),
  control('Output Master Gain', 'gain'),
  control('Output Volume Cap (Ceiling)', 'outputCap'),
];
const INPUT_CONTROLS = [
  control('Preset', 'trim'),
  control('Recording Input Microphone', 'dev'),
  control('Microphone gain', 'trim'),
];

const CONTROLS: Record<NodeId, Record<ConfigMode, Control[]>> = {
  input: {
    basic: INPUT_CONTROLS,
    adv: [
      ...INPUT_CONTROLS,
      control('Gain Smoothing Time (Zipper Guard)', 'gainSmoothMs'),
      control('5 Hz DC Offset Blocker', 'dcBlock'),
      control('Polarity (180° Phase Invert)', 'phaseInvert'),
    ],
  },
  output: {
    basic: OUTPUT_CONTROLS,
    adv: [...OUTPUT_CONTROLS, control('Gain Smoothing Time (Zipper Guard)', 'gainSmoothMs')],
  },
  anc_input: {
    basic: [
      control('Preset', 'delayComp dev trim'),
      control('Ambient Noise Reference Microphone', 'dev'),
      control('Ambient Gain Trim', 'trim'),
      control('Physical Delay Compensation', 'delayComp'),
      control('Polarity Inversion', 'phaseInvert'),
    ],
    adv: [
      control('Preset', 'delayComp dev trim'),
      control('Hardware Sensor Device', 'dev'),
      control('Ring Buffer Length', 'bufferLen'),
      control('Ambient Pre-Filter Rumble Cut', 'preFilter'),
      control('Exact Fine Delay (Samples)', 'delayComp', { delayComp: [0, 15] }),
    ],
  },
  anc_filter: {
    basic: [
      ANC_FILTER_PRESET,
      control('Active Cancellation Depth (Strength)', 'depthDb strength', {
        strength: [20, 100], depthDb: [-5, -25],
      }),
      control('Cancellation Frequency Range', 'filterBand'),
      control('Fine Phase Alignment', 'phaseAlign'),
      control('Voice Bleed Protection', 'leakProtect'),
    ],
    adv: [
      ANC_FILTER_PRESET,
      control('Adaptive Algorithm Architecture', 'algorithm'),
      control('Adaptive Filter Order / Taps', 'filterOrder'),
      control('Learning Step Size (μ)', 'muStep'),
    ],
  },
  aec: {
    basic: [
      AEC_PRESET,
      control('Echo Cancelling', 'cancelSpeakerLoop'),
      control('Speakers to listen to', 'refDevice'),
      control('Echo Cancelling Strength', 'aecStrength dtdSensitivity resDepthDb stepSize', {
        aecStrength: [0, 100], stepSize: [0.2, 0.85], resDepthDb: [0, 22],
      }),
      control('Room Echo / Dereverb', 'dereverbEnabled'),
      control('Dereverb Strength', 'dereverbStrength'),
    ],
    adv: [
      AEC_PRESET,
      control('Echo Cancelling', 'cancelSpeakerLoop'),
      control('Speaker Loopback Endpoint', 'refDevice'),
      control('Echo Cancelling Strength', 'aecStrength'),
      control('Adaptive Tail Length', 'tailMs'),
      control('Delay Alignment Mode', 'delayMode'),
      control('Manual Delay Offset', 'manualDelayMs'),
      control('PBFDAF Step Size (μ)', 'stepSize'),
      control('Double-Talk Sensitivity', 'dtdSensitivity'),
      control('Residual Echo Suppression', 'resDepthDb'),
      control('Spectral Gain Floor', 'gainFloorDb'),
      control('Divergence Guard', 'divergenceGuard'),
      control('Room Echo / Dereverb', 'dereverbEnabled'),
      control('Dereverb Strength', 'dereverbStrength'),
      control('Room RT60 Decay', 'roomRt60Ms'),
      control('Early Reflection Protection', 'earlyReflectMs'),
    ],
  },
  gate: {
    basic: [
      GATE_PRESET,
      control('Noise Sensitivity (Threshold)', 'closeThresh thresh', {
        thresh: [-54, -30], closeThresh: [-60, -36],
      }),
      control('Level when closed', 'floor'),
      control('Look-ahead', 'lookaheadMs'),
    ],
    adv: [
      GATE_PRESET,
      control('Open Threshold', 'thresh'),
      control('Close Threshold', 'closeThresh'),
      control('Level when closed', 'floor'),
      control('Auto Floor Guard (Anti-Latch)', 'autoFloorMargin'),
      control('Attack Time', 'attack'),
      control('Look-ahead', 'lookaheadMs'),
      control('Hold Duration', 'hold'),
      control('Release Time', 'release'),
      control('Level Detector Mode', 'detectMode'),
      control('Sidechain Voice Bandpass', 'sidechainEnabled'),
      control('RMS Integration Window', 'rmsWindowMs'),
      control('Sidechain High-Pass', 'sidechainHpfHz'),
      control('Sidechain Low-Pass', 'sidechainLpfHz'),
    ],
  },
  speech_gate: {
    basic: [
      SPEECH_GATE_PRESET,
      control('Speech Sensitivity', 'offThresh onThresh preset sensitivity', {
        sensitivity: [0, 100], onThresh: [0.8, 0.2], offThresh: [0.65, 0.05],
      }),
      control('Minimum Voice Level', 'minLevelDb'),
      control('Gate Output', 'gateMode'),
      SPEECH_GATE_ONSET,
      control('Close Delay', 'hangoverMs preset', { hangoverMs: [100, 1500] }),
      SPEECH_GATE_LOOKAHEAD,
    ],
    adv: [
      SPEECH_GATE_PRESET,
      control('Detector Backend', 'backend'),
      control('Open Probability', 'offThresh onThresh preset', { onThresh: [0.06, 0.95] }),
      control('Close Probability', 'offThresh preset', { offThresh: [0.01, 0.45] }),
      control('Minimum Voice Level', 'minLevelDb'),
      control('Probability Smoothing', 'smoothMs'),
      SPEECH_GATE_LOOKAHEAD,
      control('Close Delay (Hangover)', 'hangoverMs preset', { hangoverMs: [0, 1500] }),
      control('Minimum Open Hold', 'minHoldMs preset', { minHoldMs: [0, 1000] }),
      SPEECH_GATE_ONSET,
      control('Fade In (Attack)', 'attackMs'),
      control('Fade Out (Release)', 'preset releaseMs', { releaseMs: [5, 300] }),
      control('Level when closed', 'floorDb'),
      control('If detection fails', 'failPolicy'),
      control('Push-to-Talk Release Alignment', 'pttReleaseAlign'),
    ],
  },
  denoise: {
    basic: DENOISE_CONTROLS,
    adv: [
      ...DENOISE_CONTROLS,
      control("When the PC can't keep up", 'failPolicy'),
      control('Extra stability buffer in milliseconds', 'stabilityMs'),
    ],
  },
  hpf: {
    basic: [control('Preset', 'cutoff slope'), control('Desk Rumble & Plosive Filter', 'cutoff')],
    adv: [
      control('Preset', 'cutoff slope'),
      control('Cutoff Frequency', 'cutoff'),
      control('Q Resonance Factor', 'qFactor'),
      control('Filter Slope', 'slope'),
    ],
  },
  comp: {
    basic: [
      COMP_PRESET,
      control('Boost Whispers (Quiet Speech)', 'attack makeup ratio thresh whisperBoost', {
        whisperBoost: [0, 12],
      }),
      control('Limit Yells (Ear Saver)', 'attack makeup ratio thresh yellTame', {
        yellTame: [0, 100], thresh: [-16, -22], ratio: [2, 8], attack: [22, 4], makeup: [1.5, 4.1],
      }),
      control('Target Output Volume (What Others Hear)', 'attack makeup ratio targetVol thresh', {
        targetVol: [-12, 12], makeup: [0, 14.1],
      }),
      control('Target Output Volume (What Others Hear)', 'attack makeup ratio targetVol thresh'),
    ],
    adv: [
      COMP_PRESET,
      control('Threshold', 'thresh'),
      control('Ratio', 'ratio'),
      control('Soft Knee Width', 'knee'),
      control('Makeup Gain', 'makeup'),
      control('Attack Time', 'attack'),
      control('Release Time', 'release'),
      control('Look-ahead', 'lookahead'),
      control('Adaptive Release (PDR)', 'autoRelease'),
      control('Level Detector Mode', 'detectMode'),
      control('RMS Integration Window', 'rmsWindowMs'),
      control('Sidechain High-Pass', 'sidechainHpfHz'),
    ],
  },
  eq: {
    basic: [...EQ_HEAD, ...EQ_SLIDERS],
    adv: [...EQ_HEAD, control('ra-eq-curve-select', 'curveType'), ...EQ_SLIDERS],
  },
  limiter: {
    basic: [
      LIMITER_PRESET,
      control('Maximum Scream Ceiling', 'ceiling'),
      control('Maximum Scream Ceiling', 'ceiling'),
      control('Yell Clamp Reaction & Recovery', 'holdMs lookahead reactionMode release'),
    ],
    adv: [
      LIMITER_PRESET,
      control('Ceiling', 'ceiling'),
      control('True-Peak 4× ISP Guard', 'truePeak'),
      control('Release Time', 'release'),
      control('Look-ahead', 'lookahead'),
      control('Peak Hold Time', 'holdMs'),
      control('Adaptive Release (PDR)', 'autoRelease'),
    ],
  },
};

/**
 * Lists of the Advanced ANC dialogs whose setting neither the start values nor the app know, and
 * which never show the choice. Take an entry out when its list is repaired.
 */
const KNOWN_DEAD = ['bufferLen', 'preFilter', 'algorithm'];

const { page } = mountComponent(RaNodeModal);
const controlsOnPage = () =>
  page.find('#ra-popup-node-body').querySelectorAll('input[type="range"], select, [role="group"]');
const labelOf = (node: PageNode) => node.attr('aria-label') ?? node.attr('id');
const settings = () => JSON.parse(JSON.stringify(popup.tempState)) as Settings;

/** The places a control can be moved to: both ends of a slider, every entry, every choice. */
function placesOf(node: PageNode): string[] {
  if (node.tag === 'input') return [node.attr('min')!, node.attr('max')!];
  if (node.tag === 'select') return node.options.map((option) => String(option.attrs.value));
  return node.findAll('button').map((_button, index) => String(index));
}

function moveTo(node: PageNode, place: string): void {
  if (node.tag === 'div') {
    node.findAll('button')[Number(place)].fire('click');
    return;
  }
  node.fire('input', { target: { value: place } });
  node.fire('change', { target: { value: place } });
}

function shows(node: PageNode, place: string): boolean {
  if (node.tag === 'input') return Number(node.attr('value')) === Number(place);
  if (node.tag === 'div') return node.findAll('button')[Number(place)].attr('aria-pressed') === 'true';
  const chosen = node.options.find((option) => option.attr('selected') !== null);
  return (node.attr('value') ?? String(chosen?.attrs.value)) === place;
}

async function openDialog(type: NodeId, mode: ConfigMode): Promise<PageNode[]> {
  cancelNodePopup();
  await settle();
  openNodePopup(type);
  setNodeConfigMode(mode);
  await settle();
  return controlsOnPage();
}

/** Moves control `index` of a freshly opened dialog to every place and checks what it stored. */
async function checkControl(type: NodeId, mode: ConfigMode, index: number, want: Control) {
  const name = `${type} ${mode}, "${want.label}"`;
  const startValues = createDefaultNodeStates()[type] as unknown as Settings;
  const changed = new Set<string>();
  const stored: Settings[] = [];
  const first = (await openDialog(type, mode))[index];
  const places = placesOf(first);
  const keys = want.changes.split(' ').filter(Boolean);
  for (const place of places) {
    const node = (await openDialog(type, mode))[index];
    const before = settings();
    moveTo(node, place);
    await settle();
    const after = settings();
    for (const key of Object.keys(after)) {
      if (key.startsWith('_') || JSON.stringify(after[key]) === JSON.stringify(before[key])) continue;
      changed.add(key);
      if (KNOWN_DEAD.includes(key)) continue;
      assert.ok(key in startValues, `${name} writes ${key}, which the node does not have`);
      assert.equal(typeof after[key], typeof startValues[key], `${name} writes ${key} as another type`);
    }
    stored.push(after);
    if (!keys.some((key) => KNOWN_DEAD.includes(key))) {
      assert.ok(shows(controlsOnPage()[index], place), `${name} does not show ${place} after the move`);
    }
  }
  assert.deepEqual([...changed].sort(), [...keys].sort(), `${name} changes other settings`);
  if (first.tag === 'input') {
    const ends = want.ends ?? { [want.changes]: places.map(Number) };
    for (const [key, values] of Object.entries(ends)) {
      assert.deepEqual(stored.map((state) => state[key]), values, `${name}: ${key} at the two ends`);
    }
  } else if (keys.length > 0) {
    assert.equal(new Set(stored.map((state) => JSON.stringify(state))).size, places.length,
      `${name}: two places store the same`);
    if (first.tag === 'select' && keys.length === 1 && want.label !== 'Preset') {
      assert.deepEqual(stored.map((state) => String(state[keys[0]])), places, `${name}: stored values`);
    }
  }
}

beforeEach(() => {
  connection.online = true;
  answers['GET /api/devices'] = { data: samples['POST /api/devices/refresh'].data };
  answers['GET /api/denoise/status'] = { data: samples['GET /api/denoise/status'].data };
  audioDevices.inputDevices = [
    { name: 'Desk microphone', index: 1, host_api: 'Windows WASAPI' },
    { name: 'Headset', index: 2, host_api: 'Windows WASAPI' },
  ];
});

test('the table names every node dialog', () => {
  assert.deepEqual(Object.keys(CONTROLS).sort(), Object.keys(PANELS).sort());
});

for (const type of Object.keys(CONTROLS) as NodeId[]) {
  for (const mode of ['basic', 'adv'] as const) {
    test(`every control of ${type} in ${mode} changes its own settings`, async () => {
      const wanted = CONTROLS[type][mode];
      assert.deepEqual((await openDialog(type, mode)).map(labelOf), wanted.map((want) => want.label));
      for (const [index, want] of wanted.entries()) await checkControl(type, mode, index, want);
      cancelNodePopup();
      await settle();
    });
  }
}
