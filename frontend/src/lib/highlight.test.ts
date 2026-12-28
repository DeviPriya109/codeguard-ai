import { expect, it } from 'vitest';
import { highlight } from './highlight';

const kindOf = (source: string, text: string) => highlight(source).flat().find((t) => t.text === text)?.kind;

it('keeps the source exactly as it was', () => {
  const source = 'class A:\n    """Two\n    lines"""\n    s = f"a # {b}"  # end\n\n';
  expect(highlight(source).map((line) => line.map((t) => t.text).join('')).join('\n')).toBe(source);
});

it('does not see comments inside text, or keywords inside names', () => {
  expect(kindOf('x = "a # b"', '"a # b"')).toBe('string');
  expect(kindOf("x = rb'a'", "rb'a'")).toBe('string');
  expect(highlight('classes = in_use')[0].filter((t) => t.kind === 'keyword')).toEqual([]);
  expect(kindOf('@app.route("/")', '@app.route')).toBe('decorator');
});

it('colours every line of a long text', () => {
  expect(highlight("'''a\nb''' if x").map((line) => line[0].kind)).toEqual(['string', 'string']);
});

it('survives unfinished text', () => {
  expect(highlight('s = "open')[0].at(-1)).toEqual({ text: '"open', kind: 'string' });
  expect(highlight('"""open')).toEqual([[{ text: '"""open', kind: 'string' }]]);
});
