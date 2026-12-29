// What an input or a list holds at the time of its event.
/** The value as text. */
export const inputValue = (event: Event): string => (event.target as HTMLInputElement).value;
/** The value of a number input or a slider. */
export const inputNumber = (event: Event): number => parseFloat(inputValue(event));
