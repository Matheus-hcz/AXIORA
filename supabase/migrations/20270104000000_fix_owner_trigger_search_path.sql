-- Fixa o search_path do gatilho, como recomenda o verificador de segurança do Supabase.

alter function public.prevent_assessment_owner_change() set search_path = '';
