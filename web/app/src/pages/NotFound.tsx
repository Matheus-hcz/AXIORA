import { Link } from 'react-router';
import { Empty } from '../components/ui';
import { useTitle } from '../lib/hooks';

export default function NotFound({ app = false }: { app?: boolean }) {
  useTitle('Página não encontrada');
  return (
    <div className="container">
      <Empty title="Não encontramos isso">
        <p>O endereço pode estar errado ou o item foi excluído.</p>
        <Link to={app ? '/app' : '/'} className="btn btn-primary">
          {app ? 'Voltar ao painel' : 'Voltar ao início'}
        </Link>
      </Empty>
    </div>
  );
}
