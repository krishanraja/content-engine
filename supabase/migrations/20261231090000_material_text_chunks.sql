-- The research library's whole documents, embedded in chunks (2026-12-03).
--
-- research_find (20261202090000_research_find.sql) ranks a document by English full text over its first 200,000
-- characters only, and nothing in the library had a vector at all, so a long filing or transcript was found by its
-- opening alone and never by meaning. This table holds every research text cut into overlapping chunks, the whole
-- document, each with one Titan Text Embeddings V2 vector (1024 numbers, normalised) made on Control Center's fleet model
-- route (POST /api/models/content-engine, kind embed). The research library's hourly sweep fills it, a bounded number of
-- chunks a run (api/_researchChunks.ts, EMBED_MAX_CHUNKS_PER_RUN), newest research first; until this migration is applied
-- the sweep finds the table missing, spends nothing and says so.
--
-- A chunk is keyed by the text's sha256 (material_texts is content addressed, so a text is embedded once whatever piece
-- holds it) and its place in the text. It keeps where it starts and ends, never a copy of the words: the words stay in
-- material_texts. The server reads and adds; nothing updates or deletes a row, apart from the cascade when a text goes.

create extension if not exists vector;

create table if not exists public.material_text_chunks (
  sha256 text not null references public.material_texts(sha256) on delete cascade,
  chunk_index integer not null check (chunk_index >= 0),
  char_start integer not null check (char_start >= 0),
  char_end integer not null,
  model text not null check (char_length(model) between 1 and 120),
  embedding vector(1024) not null,
  embedded_at timestamptz not null default now(),
  primary key (sha256, chunk_index),
  constraint material_text_chunks_span check (char_end > char_start)
);

create index if not exists material_text_chunks_embedding
  on public.material_text_chunks using hnsw (embedding vector_cosine_ops);

alter table public.material_text_chunks enable row level security;
-- Supabase's default privileges grant every role everything on a new table: the server reads and adds, no more.
revoke all on public.material_text_chunks from anon, authenticated, service_role;
grant select, insert on public.material_text_chunks to service_role;
