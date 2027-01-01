-- PosturaLab v2.0 — Validação estrita do payload no servidor (PL-10)
--
-- Motivo: em SQL, um CHECK que resulta em NULL é aceito. Com as constraints
-- iniciais, um payload sem os campos esperados (ex.: `{}`) passava, e mídia dentro
-- de objetos aninhados não era detectada.
--
-- `is_valid_assessment_payload` espelha `contracts/assessment-view.v1.schema.json` e
-- nunca retorna NULL. Ao mudar o schema, atualize esta função em nova migração;
-- `supabase/tests/run.sh` confere as duas com as mesmas fixtures.
--
-- Se já houver linhas inválidas, esta migração falha em vez de ignorá-las.

begin;

-- Objeto com exatamente as chaves informadas (equivale a required + additionalProperties:false)
create function public.jsonb_has_exact_keys(obj jsonb, keys text[])
returns boolean
language sql
immutable
set search_path = ''
as $$
  select case
    when jsonb_typeof(obj) = 'object' then obj ?& keys and (obj - keys) = '{}'::jsonb
    else false
  end;
$$;

-- Número JSON dentro de [lo, hi]; limite NULL = sem limite
create function public.jsonb_number_between(v jsonb, lo numeric, hi numeric)
returns boolean
language sql
immutable
set search_path = ''
as $$
  select case
    when jsonb_typeof(v) = 'number' then
      (lo is null or (v #>> '{}')::numeric >= lo) and (hi is null or (v #>> '{}')::numeric <= hi)
    else false
  end;
$$;

create function public.jsonb_text_length_between(v jsonb, lo integer, hi integer)
returns boolean
language sql
immutable
set search_path = ''
as $$
  select case
    when jsonb_typeof(v) = 'string' then char_length(v #>> '{}') between lo and hi
    else false
  end;
$$;

create function public.is_valid_assessment_payload(p jsonb)
returns boolean
language plpgsql
immutable
set search_path = ''
as $$
declare
  uuid_re constant text := '^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$';
  reasons constant text[] := array[
    'UNCALIBRATED', 'CALIBRATION_FAILED', 'LOW_VISIBILITY', 'OUT_OF_FRAME',
    'DEGENERATE_VECTOR', 'HIGH_TEMPORAL_DISPERSION', 'INSUFFICIENT_FRAMES',
    'VIEW_ORIENTATION_MISMATCH', 'INVALID_GEOMETRY', 'EXTREME_VALUE'
  ];
  img jsonb := p->'image';
  det jsonb := p->'detector';
  cal jsonb := p->'calibration';
  qua jsonb := p->'quality';
  item jsonb;
  lm_name text;
  cal_field text;
begin
  -- `is not true` trata NULL como falha em todas as verificações.
  if (public.jsonb_has_exact_keys(p, array[
        'schema_version', 'assessment_id', 'client_capture_id', 'captured_at', 'view_type',
        'protocol_version', 'source', 'image', 'coordinate_space', 'detector',
        'calibration', 'quality', 'landmarks', 'metrics'])
      and jsonb_typeof(p->'schema_version') = 'string'
      and p->>'schema_version' ~ '^1\.\d+\.\d+$'
      -- No envio autenticado `assessment_id` é obrigatório (null só existe offline)
      and p->>'assessment_id' ~ uuid_re
      and p->>'client_capture_id' ~ uuid_re
      and p->>'captured_at' ~ '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$'
      and p->>'view_type' in ('frontal', 'lateral_left', 'lateral_right')
      and p->>'protocol_version' = 'static-1.0'
      and p->>'source' in ('webcam', 'image_file', 'synthetic_fixture')
      and p->>'coordinate_space' = 'image_normalized_xy') is not true then
    return false;
  end if;

  if (public.jsonb_has_exact_keys(img, array['width_px', 'height_px', 'mirrored'])
      and public.jsonb_number_between(img->'width_px', 1, 16384)
      and public.jsonb_number_between(img->'height_px', 1, 16384)
      and mod((img->>'width_px')::numeric, 1) = 0
      and mod((img->>'height_px')::numeric, 1) = 0
      and jsonb_typeof(img->'mirrored') = 'boolean') is not true then
    return false;
  end if;

  if (public.jsonb_has_exact_keys(det, array['name', 'model_variant', 'model_version', 'engine_version'])
      and det->>'name' in ('mediapipe_pose_landmarker', 'yolo_pose', 'rtmpose', 'synthetic')
      and public.jsonb_text_length_between(det->'model_variant', 1, 64)
      and public.jsonb_text_length_between(det->'model_version', 1, 64)
      and public.jsonb_text_length_between(det->'engine_version', 1, 32)) is not true then
    return false;
  end if;

  if (public.jsonb_has_exact_keys(cal, array[
        'method', 'scale_cm_per_px', 'reference_length_cm', 'reference_length_px'])
      and cal->>'method' in ('none', 'reference_object', 'reported_height')) is not true then
    return false;
  end if;
  foreach cal_field in array array['scale_cm_per_px', 'reference_length_cm', 'reference_length_px'] loop
    if cal->>'method' = 'none' then
      if jsonb_typeof(cal->cal_field) <> 'null' then return false; end if;
    elsif (public.jsonb_number_between(cal->cal_field, 0, null)
           and (cal->>cal_field)::numeric > 0) is not true then
      return false;
    end if;
  end loop;

  if (public.jsonb_has_exact_keys(qua, array['status', 'frames_total', 'frames_valid', 'warnings'])
      and qua->>'status' in ('accepted', 'retry', 'rejected')
      and public.jsonb_number_between(qua->'frames_total', 1, null)
      and public.jsonb_number_between(qua->'frames_valid', 0, (qua->>'frames_total')::numeric)
      and mod((qua->>'frames_total')::numeric, 1) = 0
      and mod((qua->>'frames_valid')::numeric, 1) = 0
      and jsonb_typeof(qua->'warnings') = 'array'
      and jsonb_array_length(qua->'warnings') <= 16
      and qua->'warnings' <@ to_jsonb(reasons)) is not true then
    return false;
  end if;
  if (select count(*) <> count(distinct w) from jsonb_array_elements(qua->'warnings') w) then
    return false;
  end if;

  if (jsonb_typeof(p->'landmarks') = 'object' and p->'landmarks' <> '{}'::jsonb) is not true then
    return false;
  end if;
  for lm_name, item in select key, value from jsonb_each(p->'landmarks') loop
    if (lm_name in (
          'nose', 'left_ear', 'right_ear', 'left_shoulder', 'right_shoulder', 'left_hip',
          'right_hip', 'left_knee', 'right_knee', 'left_ankle', 'right_ankle')
        and public.jsonb_has_exact_keys(item, array['x', 'y', 'visibility'])
        and jsonb_typeof(item->'x') = 'number'
        and jsonb_typeof(item->'y') = 'number'
        and (jsonb_typeof(item->'visibility') = 'null'
             or public.jsonb_number_between(item->'visibility', 0, 1))) is not true then
      return false;
    end if;
  end loop;

  if jsonb_typeof(p->'metrics') <> 'array' then return false; end if;
  if jsonb_array_length(p->'metrics') not between 1 and 32 then return false; end if;
  for item in select value from jsonb_array_elements(p->'metrics') loop
    if (public.jsonb_has_exact_keys(item, array[
          'id', 'side', 'value', 'unit', 'status', 'temporal_sd', 'estimated_error',
          'reason', 'method_version'])
        and item->>'id' in (
          'shoulder_tilt', 'shoulder_height_difference', 'hip_line_tilt',
          'hip_height_difference', 'trunk_lateral_tilt', 'shoulder_ankle_offset',
          'knee_projected_angle', 'head_shoulder_angle', 'head_shoulder_offset',
          'trunk_sagittal_tilt')
        and item->>'side' in ('none', 'left', 'right')
        and item->>'unit' in ('deg', 'cm')
        and item->>'status' in ('valid', 'low_quality', 'unavailable')
        and jsonb_typeof(item->'method_version') = 'string'
        and item->>'method_version' ~ '^\d+\.\d+\.\d+$'
        and (jsonb_typeof(item->'temporal_sd') = 'null'
             or public.jsonb_number_between(item->'temporal_sd', 0, null))
        and (jsonb_typeof(item->'estimated_error') = 'null'
             or public.jsonb_number_between(item->'estimated_error', 0, null))
        and (jsonb_typeof(item->'reason') = 'null' or item->>'reason' = any (reasons))
        and case when item->>'status' = 'unavailable'
              then jsonb_typeof(item->'value') = 'null'
                   and jsonb_typeof(item->'temporal_sd') = 'null'
                   and jsonb_typeof(item->'reason') = 'string'
              else jsonb_typeof(item->'value') = 'number'
            end) is not true then
      return false;
    end if;
  end loop;

  -- Métricas únicas por (id, lado): regra da especificação que o JSON Schema não expressa
  return (
    select count(*) = count(distinct (m->>'id', m->>'side'))
    from jsonb_array_elements(p->'metrics') m
  );
end;
$$;

alter table public.assessment_views
  drop constraint assessment_views_payload_object_chk,
  drop constraint assessment_views_payload_match_chk,
  drop constraint assessment_views_frames_chk,
  add constraint assessment_views_payload_valid_chk
    check (public.is_valid_assessment_payload(payload)),
  -- Colunas indexadas iguais ao payload; `is true` recusa campo ausente
  add constraint assessment_views_payload_match_chk
    check ((
      lower(payload->>'assessment_id') = assessment_id::text
      and lower(payload->>'client_capture_id') = client_capture_id::text
      and payload->>'view_type' = view_type
      and payload->>'schema_version' = schema_version
      and payload->>'protocol_version' = protocol_version
      and (payload->>'captured_at')::timestamptz = captured_at
    ) is true);

commit;
