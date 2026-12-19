-- Compatibiliza · canal WhatsApp (fases 4 y 5)
-- mensajes: todo lo que entra y sale por WhatsApp. Es la fuente del modo de
-- respaldo (los mensajes en pantalla), de los acuses de recibo y de los
-- recordatorios. Guarda teléfonos: se borra junto con especialistas al
-- terminar la demo (DELETE /especialistas).

alter table public.especialistas
  add constraint especialistas_proyecto_telefono_key unique (proyecto_id, telefono);

create table public.mensajes (
  id             bigint generated always as identity primary key,
  proyecto_id    uuid not null references public.proyectos(id) on delete cascade,
  sid            text,                      -- id del mensaje en WhatsApp (dedupe de reintentos)
  direccion      text not null check (direccion in ('entrante', 'saliente')),
  telefono       text,                      -- null: nadie registrado en ese rol (solo pantalla)
  rol            text,
  tipo           text not null,             -- texto, audio, foto, aviso_cambio, consulta, respuesta, recordatorio...
  texto          text not null default '',
  media_url      text,                      -- saliente: URL de la imagen; entrante: id del adjunto en WhatsApp
  hallazgo_id    text,
  cambio_id      text,
  estado         text not null,             -- recibido | enviado | respaldo | fallido
  requiere_acuse boolean not null default false,
  acusado_en     timestamptz,
  recordado_en   timestamptz,
  creado_en      timestamptz not null default now()
);

create unique index mensajes_proyecto_sid_idx on public.mensajes (proyecto_id, sid) where sid is not null;
create index mensajes_proyecto_fecha_idx     on public.mensajes (proyecto_id, id desc);
create index mensajes_proyecto_telefono_idx  on public.mensajes (proyecto_id, telefono);

-- Igual que el resto: RLS activo y sin políticas; solo el backend (service_role).
alter table public.mensajes enable row level security;
