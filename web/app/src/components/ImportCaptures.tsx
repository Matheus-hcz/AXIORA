import { useId, useRef, useState, type DragEvent } from 'react';
import { ContractError, MAX_FILE_BYTES, parseCaptureFile } from '../lib/contract';
import { VIEW_LABELS } from '../lib/labels';
import type { AssessmentViewV1 } from '../types/assessment';
import { Icon } from './Icon';

export interface ReadResult {
  file: string;
  captures: AssessmentViewV1[];
  error?: string;
}

export function describeCaptures(captures: AssessmentViewV1[]): string {
  return captures.map((c) => VIEW_LABELS[c.view_type]).join(', ');
}

async function readFiles(files: File[]): Promise<ReadResult[]> {
  return Promise.all(
    files.map(async (file) => {
      try {
        if (file.size > MAX_FILE_BYTES) throw new ContractError('O arquivo é maior que 10 MB.');
        return { file: file.name, captures: parseCaptureFile(await file.text()) };
      } catch (error) {
        const known = error instanceof ContractError;
        return { file: file.name, captures: [], error: known ? error.message : 'Não foi possível ler o arquivo.' };
      }
    }),
  );
}

interface Props {
  onRead: (results: ReadResult[]) => void;
  disabled?: boolean;
}

export function CaptureDropzone({ onRead, disabled }: Props) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);

  const take = async (files: FileList | null) => {
    if (!files?.length || disabled) return;
    const results = await readFiles([...files]);
    if (input.current) input.current.value = '';
    onRead(results);
  };
  const drag = (inside: boolean) => (event: DragEvent) => {
    event.preventDefault();
    setOver(inside);
  };

  return (
    <label
      htmlFor={id}
      className={`dropzone${over ? ' is-over' : ''}${disabled ? ' is-disabled' : ''}`}
      onDragOver={drag(true)}
      onDragLeave={drag(false)}
      onDrop={(event) => {
        drag(false)(event);
        void take(event.dataTransfer.files);
      }}
    >
      <Icon name="upload" size={26} />
      <span>
        <strong>Escolha os arquivos JSON</strong> ou solte-os aqui
      </span>
      <small>Só medidas e coordenadas. Fotos e vídeos nunca são aceitos.</small>
      <input
        ref={input}
        id={id}
        type="file"
        accept=".json,application/json"
        multiple
        disabled={disabled}
        className="visually-hidden"
        onChange={(event) => void take(event.target.files)}
      />
    </label>
  );
}
