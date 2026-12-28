// A small colouriser for Python. It only recognises comments, text, numbers, keywords and decorators.

export interface Token { text: string; kind: 'comment' | 'string' | 'keyword' | 'number' | 'decorator' | 'plain' }

const KEYWORDS = new Set(`and as assert async await break class continue def del elif else except False finally for from global if
  import in is lambda None nonlocal not or pass raise return True try while with yield`.split(/\s+/));

// Order matters: a comment or text must be matched before the words inside it.
const PATTERN = /(#[^\r\n]*)|((?:(?<!\w)[rbfuRBFU]{1,2})?(?:"""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?))|(@[\w.]+)|(\b\d[\w.]*)|([A-Za-z_]\w*)/g;

/** Returns the coloured pieces of each line. */
export function highlight(source: string): Token[][] {
  const lines: Token[][] = [[]];
  const add = (text: string, kind: Token['kind']) => {
    text.split(/\r\n|\r|\n/).forEach((part, i) => {
      if (i > 0) lines.push([]); // text in triple quotes can cover several lines
      if (part) lines[lines.length - 1].push({ text: part, kind });
    });
  };
  let end = 0;
  for (const match of source.matchAll(PATTERN)) {
    add(source.slice(end, match.index), 'plain');
    const [text, comment, string, decorator, number] = match;
    add(text, comment ? 'comment' : string ? 'string' : decorator ? 'decorator' : number ? 'number'
      : KEYWORDS.has(text) ? 'keyword' : 'plain');
    end = match.index + text.length;
  }
  add(source.slice(end), 'plain');
  return lines;
}
