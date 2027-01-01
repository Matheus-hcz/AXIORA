const BY_CODE: Record<string, string> = {
  invalid_credentials: 'E-mail ou senha incorretos.',
  email_not_confirmed: 'Confirme seu e-mail antes de entrar. Procure a mensagem na caixa de entrada ou no spam.',
  weak_password: 'Essa senha é fraca. Use pelo menos 8 caracteres, com letras e números.',
  same_password: 'A nova senha precisa ser diferente da atual.',
  over_email_send_rate_limit: 'Muitos e-mails pedidos em pouco tempo. Aguarde alguns minutos.',
  over_request_rate_limit: 'Muitas tentativas. Aguarde alguns minutos.',
  email_address_invalid: 'Esse e-mail não é válido.',
  email_address_not_authorized: 'O envio de e-mails ainda não está configurado para este endereço.',
  signup_disabled: 'Novos cadastros estão fechados no momento.',
  session_not_found: 'Sua sessão terminou. Entre novamente.',
  otp_expired: 'Esse link expirou ou já foi usado. Peça um novo.',
  '23514': 'O servidor recusou os dados por não seguirem o contrato.',
  '42501': 'Você não tem permissão para fazer isso.',
};

export function errorMessage(error: unknown): string {
  const { code, message = '', hint, name } = (error ?? {}) as Record<string, string | undefined>;
  if (hint === 'REAUTHENTICATION_REQUIRED') return 'Confirme sua senha novamente para continuar.';
  if (code && BY_CODE[code]) return BY_CODE[code];
  if (message === 'SUPABASE_NOT_CONFIGURED') return 'O banco de dados ainda não foi conectado a este site.';
  if (name === 'AuthRetryableFetchError' || /fetch|network/i.test(message)) {
    return 'Sem conexão com o servidor. Verifique a internet e tente de novo.';
  }
  return 'Algo deu errado. Tente de novo em instantes.';
}
