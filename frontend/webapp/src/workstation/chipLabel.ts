// A chip label such as "Clean Room (-40 dB)" is a name and, in brackets at the end, its detail.

/** A choice's name and the addition shown under it. */
export interface ChipLabelParts {
  name: string;
  detail: string;
}

/** The text before the brackets and the text inside the brackets that end a label. */
const NAME_AND_DETAIL = /^(?<name>.*?)\s*\((?<detail>[^()]*)\)$/;

/** A label that does not end in brackets is all name, and its detail is empty. */
export function splitChipLabel(text: string): ChipLabelParts {
  const groups = NAME_AND_DETAIL.exec(text)?.groups;
  return groups ? { name: groups.name, detail: groups.detail } : { name: text, detail: '' };
}
