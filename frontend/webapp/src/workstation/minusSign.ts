// Numbers on screen are written with the minus sign of the design, not with a hyphen.

/** U+2212. */
export const MINUS_SIGN = '−';

/** A hyphen that starts a number: not one inside a name such as "2-IN" or "DPDFNet-8". */
const NUMBER_HYPHEN = /(?<![A-Za-z0-9])-(?=\d)/g;

/** The same text with a minus sign before every negative number. For shown text only: never parse the result. */
export function withMinusSign(text: string): string {
  return text.replace(NUMBER_HYPHEN, MINUS_SIGN);
}

/** A number with a plus sign before it when it is above zero; zero has no sign. */
export function signedText(value: number, digits = 1): string {
  return `${value > 0 ? '+' : ''}${value.toFixed(digits)}`;
}
