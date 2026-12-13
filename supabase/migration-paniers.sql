-- Paniers du mode commande enregistrés dans la base (même panier sur tous les appareils, visible entre bar et cave)
create table if not exists public.paniers (
  cote text primary key check (cote in ('cave','bar')),
  contenu jsonb not null default '{}'::jsonb,
  maj_le timestamptz not null default now()
);
alter table public.paniers enable row level security;
drop policy if exists "admins gerent paniers" on public.paniers;
create policy "admins gerent paniers" on public.paniers for all using (public.est_admin()) with check (public.est_admin());
grant select, insert, update, delete on public.paniers to authenticated;
