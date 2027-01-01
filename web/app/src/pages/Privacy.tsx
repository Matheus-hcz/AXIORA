import { Link } from 'react-router';
import { PageHeader } from '../components/ui';
import { useTitle } from '../lib/hooks';

const contact = import.meta.env.VITE_CONTACT_EMAIL as string | undefined;

export default function Privacy() {
  useTitle('Privacidade');
  return (
    <div className="container prose">
      <PageHeader title="Privacidade" lead="O que o site guarda, por que guarda e como apagar." />

      <h2>O que nunca é enviado</h2>
      <p>
        Fotos, vídeos e quadros da câmera. A análise acontece no seu computador e o banco de dados
        recusa arquivos com mídia.
      </p>

      <h2>O que é guardado</h2>
      <ul>
        <li>Seu e-mail e sua senha, para o login. A senha fica guardada de forma embaralhada, que não dá para ler.</li>
        <li>O nome de exibição, se você quiser informar um.</li>
        <li>O nome e a data de cada avaliação.</li>
        <li>As capturas: posição estimada de pontos do corpo, medidas, qualidade e dados técnicos do modelo.</li>
      </ul>
      <p>
        Medidas do corpo ligadas a uma conta podem ser dados sensíveis de saúde pela LGPD. Por isso,
        use apelidos ou códigos no nome das avaliações e evite nomes completos.
      </p>

      <h2>Para que serve</h2>
      <p>
        Só para mostrar, comparar e exportar as suas próprias medidas. Não há propaganda, rastreador
        nem venda de dados, e as medidas não são usadas para diagnóstico.
      </p>

      <h2>Quem tem acesso</h2>
      <p>
        Dentro do site, só a sua conta vê os seus dados, e essa regra é aplicada pelo próprio banco.
        Dois fornecedores hospedam o serviço: Supabase (login e banco de dados) e Vercel (páginas do
        site). Eles registram dados técnicos de acesso, como o endereço IP. Quem administra o projeto
        tem acesso técnico ao banco para manutenção.
      </p>

      <h2>Por quanto tempo</h2>
      <p>
        Até você apagar. Dá para excluir uma captura, uma avaliação ou a conta inteira em{' '}
        <Link to="/app/settings">Ajustes</Link>. A exclusão vale na hora; cópias de segurança do
        fornecedor, se houver, são substituídas no ciclo normal delas.
      </p>

      <h2>Seus direitos</h2>
      <p>
        Em Ajustes você baixa todos os seus dados em um arquivo e corrige ou apaga o que quiser. Para
        registrar dados de outra pessoa, peça o consentimento dela antes. O site não é para menores
        de 18 anos.
      </p>

      <h2>Contato</h2>
      <p>
        {contact ? (
          <>
            Escreva para <a href={`mailto:${contact}`}>{contact}</a>.
          </>
        ) : (
          <>
            Abra uma conversa no{' '}
            <a href="https://github.com/Matheus-hcz/AXIORA/issues">repositório do projeto</a>. As
            mensagens de lá são públicas: não inclua dados pessoais.
          </>
        )}
      </p>
    </div>
  );
}
