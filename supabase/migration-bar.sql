-- Back office bar : tables séparées de la carte des vins, réservées aux comptes de la table admins
create table if not exists public.bar_sections (
  id text primary key,
  nom text not null,
  ordre int not null default 0
);
create table if not exists public.bar_produits (
  id uuid primary key default gen_random_uuid(),
  section text references public.bar_sections(id) on delete set null,
  ordre int not null default 0,
  marque text, nom text, categorie text, contenance text,
  fournisseur text, "prixAchat" numeric, "prixVente" numeric,
  stock int, seuil int, note text,
  actif boolean not null default true,
  cree_le timestamptz not null default now()
);
create table if not exists public.bar_commandes (like public.commandes including defaults including constraints including identity);
do $$ begin
  if not exists (select 1 from pg_constraint where conrelid = 'public.bar_commandes'::regclass and contype = 'p') then
    alter table public.bar_commandes add primary key (id);
  end if;
end $$;
alter table public.bar_sections enable row level security;
alter table public.bar_produits enable row level security;
alter table public.bar_commandes enable row level security;
drop policy if exists "admins gerent bar_sections" on public.bar_sections;
drop policy if exists "admins gerent bar_produits" on public.bar_produits;
drop policy if exists "admins gerent bar_commandes" on public.bar_commandes;
create policy "admins gerent bar_sections" on public.bar_sections for all using (public.est_admin()) with check (public.est_admin());
create policy "admins gerent bar_produits" on public.bar_produits for all using (public.est_admin()) with check (public.est_admin());
create policy "admins gerent bar_commandes" on public.bar_commandes for all using (public.est_admin()) with check (public.est_admin());
insert into public.bar_sections (id, nom, ordre) values
  ('b1','Spiritueux',1),('b2','Bières et cidres',2),('b3','Softs, sirops et jus',3),('b4','Fournitures bar',4)
on conflict (id) do nothing;
do $$ begin
  begin alter publication supabase_realtime add table public.bar_produits, public.bar_sections; exception when others then null; end;
end $$;
alter table public.bar_produits add column if not exists portions int;
grant select, insert, update, delete on public.bar_sections, public.bar_produits, public.bar_commandes to authenticated;
do $$ declare q text := pg_get_serial_sequence('public.bar_commandes','id'); begin
  if q is not null then execute 'grant usage, select on sequence '||q||' to authenticated'; end if;
end $$;
