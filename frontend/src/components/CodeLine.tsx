import type { Token } from '../lib/highlight';

const colors: Record<Token['kind'], string> = {
  comment: 'text-muted italic', string: 'text-[#7a4a00]', keyword: 'text-accent-600 font-semibold',
  number: 'text-[#8a2f5f]', decorator: 'text-[#8a2f5f]', plain: '',
};

export function CodeLine({ number, tokens, marked }: { number: number; tokens: Token[]; marked?: boolean }) {
  return (
    <div className={`flex ${marked ? 'bg-medium/10' : ''}`}>
      <span className="w-14 shrink-0 pr-4 text-right text-muted select-none" aria-hidden>{number}</span>
      <code className="pr-6 whitespace-pre">
        {tokens.map((t, i) => <span key={i} className={colors[t.kind]}>{t.text}</span>)}{'\n'}
      </code>
    </div>
  );
}
