// How the equalizer draws its curve through the points: the codes of the backend's CurveType.
export const EqCurveTypes = {
  PCHIP: 'pchip',
  BEZIER: 'bezier',
  BSPLINE: 'bspline',
  POLYLINE: 'polyline',
  ARC: 'arc',
  HANDLES: 'handles',
} as const;

export type EqCurveType = (typeof EqCurveTypes)[keyof typeof EqCurveTypes];

export const DEFAULT_CURVE_TYPE: EqCurveType = EqCurveTypes.PCHIP;

/** The entries of the curve list, in order. */
export const EQ_CURVE_CHOICES: ReadonlyArray<{ value: EqCurveType; label: string }> = [
  { value: EqCurveTypes.PCHIP, label: 'Monotone Spline (no overshoot)' },
  { value: EqCurveTypes.BEZIER, label: 'Cubic Bezier (Catmull-Rom)' },
  { value: EqCurveTypes.BSPLINE, label: 'B-Spline (smooths past points)' },
  { value: EqCurveTypes.POLYLINE, label: 'Polyline (straight lines)' },
  { value: EqCurveTypes.ARC, label: 'Circular Arcs' },
  { value: EqCurveTypes.HANDLES, label: 'Draggable Tangent Handles' },
];

/** True for a curve type this page knows. */
export function isEqCurveType(value: unknown): value is EqCurveType {
  return EQ_CURVE_CHOICES.some((choice) => choice.value === value);
}
