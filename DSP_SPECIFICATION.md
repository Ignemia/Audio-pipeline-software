# ResonantAudio DSP Specification

This document details the mathematical models, parameter ranges, operational equations, and signal flow for every processing node in ResonantAudio.

---

## 1. Global Signal Representation

- **Data Format**: 32-bit floating point (`float32`), single-channel **mono**.
- **Nominal Range**: $[-1.0, +1.0]$ corresponding to $[-\infty\text{ dBFS}, 0\text{ dBFS}]$.
- **Internal Sample Rate ($f_s$)**: $48{,}000\text{ Hz}$.
- **Node Configuration Hierarchy**: Every node supports **Basic Mode** (safe, constrained macro-controls) and **Advanced Mode** (unrestricted low-level DSP parameters). Switching modes in the global Settings dialog propagates to all nodes in the pipeline; switching modes within an individual node popup applies exclusively to that specific node instance.

---

## 2. Input Resampler & Format Adapter

If the hardware microphone does not natively provide $48\text{ kHz}$ float32:
- **Resampling**: Polyphase FIR interpolation/decimation or linear/cubic spline interpolation for low latency.
- **Conversion**:
  - 16-bit integer to float32: $x[n] = \frac{x_{\text{int}}[n]}{32768.0}$
  - 24-bit integer to float32: $x[n] = \frac{x_{\text{int}}[n]}{8388608.0}$

---

## 3. Noise Gate

The noise gate silences background ambient sound (keyboard clicks, computer fans, room hum) when the user is not actively speaking.

```
       Input Level (dB)
              │
              ├───► Level Detector (Peak / RMS with Attack/Release)
              │            │
              │            ▼
              │     State Machine (CLOSED, ATTACK, OPEN, HOLD, RELEASE)
              │            │
              ▼            ▼ Gain Factor g[n] ∈ [0.0, 1.0]
          [Multiply: y[n] = x[n] * g[n]]
```

### Modes & Parameters

| Parameter | Unit | Range | Default (Basic) | Default (Advanced) |
| :--- | :--- | :--- | :--- | :--- |
| **Threshold** | dBFS | $[-80, 0]$ | $-42.0\text{ dB}$ | $-42.0\text{ dB}$ (Open) |
| **Close Threshold (Hysteresis)** | dBFS | $[-80, 0]$ | *(Auto = Threshold)* | $-48.0\text{ dB}$ |
| **Attack Time** | ms | $[0.5, 50.0]$ | $2.0\text{ ms}$ | $2.0\text{ ms}$ |
| **Hold Time** | ms | $[0, 500]$ | $20.0\text{ ms}$ | $60.0\text{ ms}$ |
| **Release Time** | ms | $[10, 1000]$ | $120.0\text{ ms}$ | $150.0\text{ ms}$ |
| **Floor (Attenuation)** | dB | $[-96, 0]$ | $-80.0\text{ dB}$ (Silence) | $-60.0\text{ dB}$ (Natural) |

### State Machine Equations
1. **Detection**: $x_{\text{dB}}[n] = 20 \log_{10}(|x[n]| + \epsilon)$
2. **Transition Rules (Advanced Mode)**:
   - If $x_{\text{dB}} \ge \text{Threshold}_{\text{open}}$: State $\rightarrow$ `ATTACK` $\rightarrow$ `OPEN`.
   - If $x_{\text{dB}} < \text{Threshold}_{\text{close}}$ while in `OPEN`: Start `HOLD` countdown timer.
   - When `HOLD` expires: State $\rightarrow$ `RELEASE` $\rightarrow$ `CLOSED`.
3. **Gain Smoothing**:
   - Attack smoothing: $g[n] = \alpha_{\text{att}} g[n-1] + (1 - \alpha_{\text{att}}) \cdot 1.0$ where $\alpha_{\text{att}} = \exp\left(-\frac{1}{f_s \cdot \tau_{\text{attack}}}\right)$
   - Release smoothing: $g[n] = \alpha_{\text{rel}} g[n-1] + (1 - \alpha_{\text{rel}}) \cdot g_{\text{floor}}$ where $\alpha_{\text{rel}} = \exp\left(-\frac{1}{f_s \cdot \tau_{\text{release}}}\right)$

---

## 4. AI Noise Removal Node

Provides deep-learning-based acoustic noise suppression. The user chooses between performance profiles based on hardware capability:

### Model Profiles & User Guidelines

| Profile | Engine | Latency Overhead | CPU Usage | Gaming Suitability | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **DeepFilterNet** | PyTorch / ONNX (Full-Band) | $\sim 10\text{–}20\text{ ms}$ | Moderate-High (4–10% CPU) | ⚠️ Acceptable for non-competitive gaming | Exceptional quality, restores voice timbre, removes erratic background noise. |
| **RNNoise** | ONNX / C-library wrapper | $\sim 2\text{–}5\text{ ms}$ | Very Low (<1% CPU) | ✅ Ideal for all games | Classical hybrid RNN/GRU model, rock-solid stability, ultra-lightweight. |
| **Off / Bypass** | None | $0\text{ ms}$ | $0\%$ | ✅ Maximum FPS | Zero processing overhead. |

### Chunking & Hop Mechanism
- AI models operate on fixed frame sizes (e.g. 480 samples = 10ms at 48kHz).
- A circular FIFO buffer accumulates incoming audio buffers to deliver exact frame sizes to the neural network with overlap-add reconstruction.

---

## 5. Peak Limiter

A brickwall peak limiter ensures that loud screams, laugh transients, or sudden microphone bumps never clip ($0\text{ dBFS}$) into the virtual device.

### Parameters
- **Ceiling**: $-0.5\text{ dBFS}$ (prevents inter-sample peaks).
- **Lookahead**: $1.0\text{ ms}$ to $3.0\text{ ms}$ (circular delay buffer).
- **Release Time**: $50.0\text{ ms}$.

### Equation
$$\text{Target Gain } g_{\text{lim}}[n] = \min\left(1.0, \frac{10^{\frac{\text{Ceiling}}{20}}}{\max_{k \in [0, N_{\text{lookahead}}]} |x[n+k]|}\right)$$
The output is delayed by $N_{\text{lookahead}}$ samples and multiplied by the smoothed gain envelope.

---

## 6. Compressor & Uniform Vocal Leveler

The dynamic range compressor controls vocal consistency, boosting quiet whispers and taming loud shouts into a uniform, broadcast-ready volume level.

```
       Output (dB)
          ▲
          │              Linear (1:1)
          │             /
          │            /
  Thresh  │-----------*
          │          /  \
          │         /     \ Compressed (Ratio: 1)
          │        /        \
          │       /           \
          └──────┴─────────────┴─────► Input (dB)
               Thresh
```

### Modes & Parameters

| Parameter | Unit | Range | Default (Basic) | Default (Advanced) |
| :--- | :--- | :--- | :--- | :--- |
| **Threshold** | dBFS | $[-60, 0]$ | $-20.0\text{ dB}$ | $-20.0\text{ dB}$ |
| **Ratio** | Ratio:1 | $[1.0, 20.0]$ | $3.5 : 1$ | $4.0 : 1$ |
| **Attack Time** | ms | $[1.0, 100.0]$ | $15.0\text{ ms}$ | $10.0\text{ ms}$ |
| **Release Time** | ms | $[20.0, 1000.0]$ | $100.0\text{ ms}$ | $120.0\text{ ms}$ |
| **Makeup Gain** | dB | $[0.0, 30.0]$ | $+4.0\text{ dB}$ | $+4.0\text{ dB}$ |
| **Knee Width** | dB | $[0.0, 20.0]$ | $0.0\text{ dB}$ (Hard) | $6.0\text{ dB}$ (Soft Knee) |
| **Boost Whispers** | dB | $[0.0, 12.0]$ | $+5.0\text{ dB}$ | $+5.0\text{ dB}$ (Upward Expansion) |
| **Limit Yells** | % | $[0, 100]$ | $60\%$ | $65\%$ (Soft-Knee Clamp Factor) |
| **Target Output Loudness** | LUFS | $[-36, -6]$ | $-14.0\text{ LUFS}$ | $-14.0\text{ LUFS}$ |

### 6.1 Uniform Vocal Leveling Formulation ("Boost Whispers & Limit Yells")
To ensure speech remains at a uniform target loudness regardless of whether the user speaks quietly or yells:

1. **Upward Whisper Expansion**:
   For low input levels above the noise gate floor ($x_{\text{in}} \in [\text{GateThresh}, \text{Thresh}]$), an upward expansion factor boosts quiet phonemes:
   $$G_{\text{whisper}}[n] = \text{BoostWhispers} \cdot \left(1.0 - \frac{x_{\text{in}}[n] - \text{GateThresh}}{\text{Thresh} - \text{GateThresh}}\right)$$
2. **Downward Yell Clamping**:
   For loud vocal bursts ($x_{\text{in}} > \text{Thresh}$), the high-ratio soft-knee compressor operates in tandem with the lookahead peak limiter to clamp peaks transparently:
   $$GR_{\text{yell}}[n] = \left(1 - \frac{1}{R}\right) \cdot (x_{\text{in}}[n] - \text{Thresh}) \cdot \left(\frac{\text{LimitYells}}{100}\right)$$
3. **Composite Leveling Equation**:
   $$GR_{\text{total}}[n] = G_{\text{whisper}}[n] - GR_{\text{yell}}[n] + \text{MakeupGain}$$

### Characteristic Curve (Soft Knee Equation)
Let $x_{\text{in}} = 20\log_{10}(|x|)$, $T = \text{Threshold}$, $R = \text{Ratio}$, $W = \text{Knee Width}$:

$$y_{\text{static}} = \begin{cases} 
x_{\text{in}} & \text{for } x_{\text{in}} \le T - \frac{W}{2} \\
x_{\text{in}} + \frac{\left(\frac{1}{R} - 1\right)\left(x_{\text{in}} - T + \frac{W}{2}\right)^2}{2W} & \text{for } |x_{\text{in}} - T| \le \frac{W}{2} \\
T + \frac{x_{\text{in}} - T}{R} & \text{for } x_{\text{in}} \ge T + \frac{W}{2}
\end{cases}$$

Gain reduction in dB:
$$GR_{\text{dB}}[n] = y_{\text{static}}[n] - x_{\text{in}}[n]$$

Smoothed via ballistics filter:
$$GR_{\text{smooth}}[n] = \alpha \cdot GR_{\text{smooth}}[n-1] + (1 - \alpha) \cdot GR_{\text{dB}}[n]$$
where $\alpha = \alpha_{\text{att}}$ if $GR_{\text{dB}} < GR_{\text{smooth}}$, else $\alpha_{\text{rel}}$.

Output sample:
$$y[n] = x[n] \cdot 10^{\frac{GR_{\text{smooth}}[n] + G_{\text{whisper}}[n] + \text{MakeupGain}}{20}}$$

---

## 7. High-Pass Filter (Low-Cut)

Removes sub-audible mechanical vibrations, desk bumps, air conditioner rumble, and vocal plosives ($P, B$ pops).

### Parameters
- **Cutoff Frequency ($f_c$)**: $20\text{ Hz}$ to $300\text{ Hz}$ (Default: $80\text{ Hz}$).
- **Slope**:
  - 2nd Order: $12\text{ dB/octave}$ ($Q = \frac{1}{\sqrt{2}} \approx 0.7071$, Butterworth).
  - 4th Order: $24\text{ dB/octave}$ (Cascaded 2x 2nd order Butterworth).

### Biquad High-Pass Coefficients (Cookbook Formula)
$$\omega_0 = 2\pi \frac{f_c}{f_s}, \quad \alpha = \frac{\sin(\omega_0)}{2Q}$$
$$b_0 = \frac{1 + \cos(\omega_0)}{2}, \quad b_1 = -(1 + \cos(\omega_0)), \quad b_2 = \frac{1 + \cos(\omega_0)}{2}$$
$$a_0 = 1 + \alpha, \quad a_1 = -2\cos(\omega_0), \quad a_2 = 1 - \alpha$$

---

## 8. Graphic EQ (7, 10, 15 & Custom Bands) with Dynamic RTA

### Band Configurations & Logarithmic Distribution

1. **7-Band (Broadcast Vocal Focus)**:
   $60\text{ Hz}, 150\text{ Hz}, 400\text{ Hz}, 1.0\text{ kHz}, 2.4\text{ kHz}, 6.0\text{ kHz}, 15.0\text{ kHz}$
2. **10-Band (ISO Standard 1-Octave)**:
   $31.25\text{ Hz}, 62.5\text{ Hz}, 125\text{ Hz}, 250\text{ Hz}, 500\text{ Hz}, 1\text{ kHz}, 2\text{ kHz}, 4\text{ kHz}, 8\text{ kHz}, 16\text{ kHz}$
3. **15-Band (Precision 2/3-Octave)**:
   $25, 40, 63, 100, 160, 250, 400, 630, 1.0k, 1.6k, 2.5k, 4.0k, 6.3k, 10.0k, 16.0k\text{ Hz}$
4. **Custom Band Count ($B \in [3, 32]$)**:
   Generated via ideal logarithmic frequency spacing:
   $$f_i = f_{\min} \cdot \left(\frac{f_{\max}}{f_{\min}}\right)^{\frac{i}{B - 1}}, \quad i \in [0, B-1]$$
   where $f_{\min} = 20\text{ Hz}$ and $f_{\max} = 20{,}000\text{ Hz}$.

### 8.1 Advanced Mode Frequency Customization & Neighbor Boundary Clamping
In Advanced mode, users can drag band nodes horizontally across the logarithmic frequency spectrum or type exact frequencies:
- **Neighbor Collision Invariant**: For every interior band $i$, its frequency is strictly clamped between its immediate neighbors:
  $$f_{i-1} + \Delta f_{\min} \le f_i \le f_{i+1} - \Delta f_{\min}$$
  where $\Delta f_{\min} \ge 5\text{ Hz}$. This prevents filter order inversion and mathematical singularity in biquad coefficient calculations.
- **Axis Locking**: Independent horizontal (`Lock H`) and vertical (`Lock V`) flags allow users to freeze frequency coordinates while auditioning gain sweeps.

### 8.2 Selectable Response Curve Interpolation Models
When rendering the interactive EQ curve in the GUI and computing inter-band response previews:
1. **Cubic Bezier**: Piecewise cubic Bezier splines with tangent slope continuity:
   $$B(t) = (1-t)^3 P_0 + 3(1-t)^2 t P_1 + 3(1-t) t^2 P_2 + t^3 P_3, \quad t \in [0, 1]$$
2. **B-Spline**: Uniform cubic B-spline blending yielding $C^2$ continuity:
   $$S_i(t) = \frac{1}{6} \begin{bmatrix} 1 & t & t^2 & t^3 \end{bmatrix} \begin{bmatrix} 1 & 4 & 1 & 0 \\ -3 & 0 & 3 & 0 \\ 3 & -6 & 3 & 0 \\ -1 & 3 & -3 & 1 \end{bmatrix} \begin{bmatrix} P_{i-1} \\ P_i \\ P_{i+1} \\ P_{i+2} \end{bmatrix}$$
3. **Polyline**: Direct linear segments $y(x) = y_i + \frac{y_{i+1} - y_i}{x_{i+1} - x_i}(x - x_i)$ for low-overhead debugging.
4. **Catmull-Rom**: Interpolating cubic spline passing precisely through all control points without overshoot.

- **Gain Range per Band**: $[-18.0\text{ dB}, +18.0\text{ dB}]$ (Default: $0.0\text{ dB}$).
- **Filter Topology**: Direct Form II Transposed Biquad Peaking EQ.

### Peaking EQ Biquad Formula (RBJ Audio EQ Cookbook)
For center frequency $f_0$, boost/cut gain $A = 10^{\frac{\text{Gain}_{\text{dB}}}{40}}$, and bandwidth $Q$:

$$\omega_0 = 2\pi \frac{f_0}{f_s}, \quad \alpha = \frac{\sin(\omega_0)}{2Q}$$
$$b_0 = 1 + \alpha A, \quad b_1 = -2\cos(\omega_0), \quad b_2 = 1 - \alpha A$$
$$a_0 = 1 + \frac{\alpha}{A}, \quad a_1 = -2\cos(\omega_0), \quad a_2 = 1 - \frac{\alpha}{A}$$

Normalized coefficients: $\bar{b}_i = \frac{b_i}{a_0}, \quad \bar{a}_i = \frac{a_i}{a_0}$.

### Difference Equation
$$y[n] = \bar{b}_0 x[n] + \bar{b}_1 x[n-1] + \bar{b}_2 x[n-2] - \bar{a}_1 y[n-1] - \bar{a}_2 y[n-2]$$

---

## 9. Real-Time Analyzer (RTA) Spectrum Analyzer

The dynamic RTA provides immediate visual feedback overlaid directly on the EQ canvas:

1. **Window Size**: $N_{\text{FFT}} = 2048$ samples ($\sim 42.6\text{ ms}$ window at $48\text{ kHz}$).
2. **Window Function**: Hann window $w[n] = 0.5 \left(1 - \cos\left(\frac{2\pi n}{N_{\text{FFT}}-1}\right)\right)$ to suppress spectral leakage.
3. **Spectral Magnitude**:
   $$X[k] = \sum_{n=0}^{N-1} x[n] w[n] e^{-j 2\pi k n / N}$$
   $$P_{\text{dB}}[k] = 20 \log_{10}\left(\frac{|X[k]|}{N} + 10^{-6}\right)$$
4. **Visual Smoothing (Ballistics)**:
   $$S[k, t] = \max\left(P_{\text{dB}}[k, t], \quad S[k, t-1] - \text{DecayRate} \cdot \Delta t\right)$$
   where $\text{DecayRate} \approx 60\text{ dB/s}$ ensures smooth, readable decay without flutter.
5. **Filter-Interactive Spectrum Visualization**:
   The RTA bars actively display the **post-EQ filtered audio**:
   $$X_{\text{post}}[k] = X_{\text{pre}}[k] \cdot \left|H_{\text{total}}\left(\frac{k \cdot f_s}{N_{\text{FFT}}}\right)\right|$$
   This visually shows the user how boosting or cutting bands directly reshapes their live voice frequency spectrum in real time.

---

## 10. Active Noise Cancellation (ANC) Dual-Mic Subtraction Filter

The ANC subsystem utilizes two physical microphones to perform real-time acoustic noise cancellation:

```
 [Main Vocal Mic: x_main[n]] ─────────┐
                                      ▼
                             [ + ] ──► ( - ) ──► [Clean Vocal: e[n]]
                               ▲
 [ANC Reference Mic: x_anc[n]] ┼──► [Adaptive Filter: h_hat[n]]
                               │          ▲
                               └──────────┴── Error Feedback (NLMS)
```

### Signal Model
- $x_{\text{main}}[n] = s[n] + v_1[n]$ (Primary mic: speech signal $s[n]$ plus ambient room noise $v_1[n]$).
- $x_{\text{anc}}[n] = v_2[n]$ (Secondary mic facing away from speaker: pure ambient noise reference).
- Acoustic path between reference mic and vocal mic is modeled as an FIR transfer function $h[n]$.

### Normalized Least Mean Squares (NLMS) Adaptive Subtraction
Let $L = 64\text{–}128$ filter taps, $\mu \in [0.01, 0.2]$ step size, $\epsilon = 10^{-6}$ regularization factor:

1. **Noise Estimate**:
   $$\hat{v}_1[n] = \sum_{k=0}^{L-1} \hat{h}_k[n] \cdot x_{\text{anc}}[n - k]$$
2. **Clean Output (Error Residual)**:
   $$e[n] = x_{\text{main}}[n] - \hat{v}_1[n]$$
3. **Weight Vector Update**:
   $$\mathbf{\hat{h}}[n+1] = \mathbf{\hat{h}}[n] + \frac{\mu}{\|\mathbf{x}_{\text{anc}}[n]\|^2 + \epsilon} \cdot e[n] \cdot \mathbf{x}_{\text{anc}}[n]$$

### Double-Talk Detection (DTD)
To prevent the adaptive filter from cancelling the user's speech when loud vocals leak into the ANC reference mic, weight updates are halted whenever vocal cross-correlation exceeds a threshold:
$$\xi[n] = \frac{|\langle x_{\text{main}}, x_{\text{anc}} \rangle|}{\|x_{\text{main}}\| \cdot \|x_{\text{anc}}\| + \epsilon} > \xi_{\text{thresh}} \implies \mu = 0$$

---

## 11. Cross-Reference Documentation

- For interactive GUI controls, geometric pin sockets, and cable routing: see [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md).
- For threading, lock-free ring buffers, and DAG execution architecture: see [`ARCHITECTURE.md`](./ARCHITECTURE.md).
- For milestone implementation schedule and testing: see [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md).

