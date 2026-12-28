/** The Markdown that the roadmap texts use: code, bold, italics and links. */
export interface RichToken {
  kind: 'text' | 'code' | 'bold' | 'italic' | 'link';
  /** What is shown; for bold, italics and links it may hold further Markdown. */
  text: string;
  /** The address of a link, as written. */
  href?: string;
}

// a code span wins over the marks inside it, so `src/api/*_controller/` stays as it is
const INSIDE = '(?:`[^`]*`|[^*`])+?';
const MARKS = new RegExp(
  [
    '`(?<code>[^`]+)`',
    `\\*\\*(?<bold>${INSIDE})\\*\\*`,
    `\\*(?![\\s*])(?<italic>${INSIDE})\\*`,
    '\\[(?<label>(?:`[^`]*`|[^\\]`])+)\\]\\((?<href>[^)\\s]+)\\)',
  ].join('|'),
  'g'
);

/** The token of one match, by the named group that took it. */
function tokenOf(groups: Record<string, string | undefined>): RichToken {
  if (groups.code !== undefined) return { kind: 'code', text: groups.code };
  if (groups.bold !== undefined) return { kind: 'bold', text: groups.bold };
  if (groups.italic !== undefined) return { kind: 'italic', text: groups.italic };
  return { kind: 'link', text: groups.label ?? '', href: groups.href };
}

/** A text cut into plain parts and marked parts, in order. */
export function richTokens(text: string): RichToken[] {
  const tokens: RichToken[] = [];
  let done = 0;
  for (const match of text.matchAll(MARKS)) {
    if (match.index > done) tokens.push({ kind: 'text', text: text.slice(done, match.index) });
    tokens.push(tokenOf(match.groups ?? {}));
    done = match.index + match[0].length;
  }
  if (done < text.length) tokens.push({ kind: 'text', text: text.slice(done) });
  return tokens;
}

/** The words without their marks, for places that cannot show them (select lists, tooltips). */
export function plainText(text: string): string {
  return richTokens(text)
    .map((token) => (token.kind === 'text' || token.kind === 'code' ? token.text : plainText(token.text)))
    .join('');
}
