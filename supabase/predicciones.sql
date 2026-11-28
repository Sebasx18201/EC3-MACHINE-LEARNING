begin;

create table public.predicciones (
    id uuid primary key,
    creado_en timestamptz not null default now(),
    nivel_alerta text not null check (nivel_alerta in ('alto', 'sin_alerta'))
);

alter table public.predicciones enable row level security;

revoke all privileges on table public.predicciones from public, anon, authenticated, service_role;
grant insert on table public.predicciones to service_role;

commit;
