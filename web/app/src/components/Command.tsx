import { useState } from 'react';

/** Comando de terminal com botão de copiar. */
export function Command({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Sem permissão da área de transferência, o texto continua selecionável.
    }
  };
  return (
    <div className="command">
      <code>{text}</code>
      <button type="button" className="btn" onClick={copy}>
        {copied ? 'Copiado' : 'Copiar'}
      </button>
    </div>
  );
}
