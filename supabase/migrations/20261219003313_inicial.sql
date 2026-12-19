-- Compatibiliza · esquema inicial (fase 0)
-- Sigue contrato/*.schema.json: cada hallazgo y cambio guarda el objeto completo
-- del contrato en `datos` y repite como columnas solo lo que se filtra u ordena.
-- Seguridad: RLS activo y sin políticas. Solo el backend escribe y lee, con la
-- llave service_role (que se salta RLS). anon y authenticated no ven nada.

create table public.proyectos (
  id         uuid primary key default gen_random_uuid(),
  nombre     text not null unique,
  creado_en  timestamptz not null default now()
);

create table public.revisiones (
  id           uuid primary key default gen_random_uuid(),
  proyecto_id  uuid not null references public.proyectos(id) on delete cascade,
  especialidad text not null check (especialidad in ('arquitectura', 'estructura', 'clima')),
  etiqueta     text not null,              -- ej. "estructura-B"
  ruta_ifc     text not null,              -- ruta en el bucket "modelos"
  creado_en    timestamptz not null default now(),
  unique (proyecto_id, etiqueta)
);

create table public.hallazgos (
  id             text not null check (id ~ '^H-[0-9]{3,}$'),
  proyecto_id    uuid not null references public.proyectos(id) on delete cascade,
  tipo           text not null,
  severidad      text not null check (severidad in ('alta', 'media', 'baja')),
  estado         text not null default 'propuesto'
                 check (estado in ('propuesto', 'aprobado', 'descartado', 'enviado', 'respondido')),
  responsable    text,
  piso           text,
  datos          jsonb not null,            -- objeto completo del contrato
  creado_en      timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  primary key (proyecto_id, id)
);

create table public.cambios (
  id          text not null check (id ~ '^C-[0-9]{3,}$'),
  proyecto_id uuid not null references public.proyectos(id) on delete cascade,
  origen      text not null,
  autor       text not null,
  texto       text not null,
  datos       jsonb not null,               -- objeto completo del contrato
  creado_en   timestamptz not null default now(),
  primary key (proyecto_id, id)
);

-- Datos de la demo (teléfonos de jueces): se borran al terminar el evento.
create table public.especialistas (
  id          uuid primary key default gen_random_uuid(),
  proyecto_id uuid not null references public.proyectos(id) on delete cascade,
  rol         text not null,
  telefono    text not null,
  nombre      text,
  creado_en   timestamptz not null default now()
);

-- Bitácora: todo lo que hace el agente o una persona. Base del registro de
-- cambios (fase 8): quién, sobre qué hallazgo o cambio, y el adjunto si hay.
create table public.eventos (
  id          bigint generated always as identity primary key,
  proyecto_id uuid not null references public.proyectos(id) on delete cascade,
  tipo        text not null,                -- ej. hallazgo_aprobado, cambio_recibido
  actor       text,                         -- coordinador, agente, estructura...
  hallazgo_id text,
  cambio_id   text,
  adjunto     text,                         -- ruta en Storage (audio, foto, captura)
  detalle     jsonb not null default '{}'::jsonb,
  creado_en   timestamptz not null default now()
);

create index hallazgos_proyecto_estado_idx on public.hallazgos (proyecto_id, estado);
create index cambios_proyecto_idx           on public.cambios (proyecto_id, creado_en desc);
create index revisiones_proyecto_idx        on public.revisiones (proyecto_id);
create index especialistas_proyecto_idx     on public.especialistas (proyecto_id);
create index eventos_proyecto_fecha_idx     on public.eventos (proyecto_id, creado_en desc);

create function public.tocar_actualizado_en() returns trigger
language plpgsql set search_path = '' as $$
begin
  new.actualizado_en := now();
  return new;
end;
$$;

create trigger hallazgos_actualizado_en
  before update on public.hallazgos
  for each row execute function public.tocar_actualizado_en();

alter table public.proyectos     enable row level security;
alter table public.revisiones    enable row level security;
alter table public.hallazgos     enable row level security;
alter table public.cambios       enable row level security;
alter table public.especialistas enable row level security;
alter table public.eventos       enable row level security;

-- Storage: buckets privados; el backend entrega URLs firmadas.
insert into storage.buckets (id, name, public) values
  ('modelos',  'modelos',  false),   -- IFC y GLB
  ('capturas', 'capturas', false)    -- imágenes de choques
on conflict (id) do nothing;
