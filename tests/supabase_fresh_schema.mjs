// Isolated local SQL checks with PGlite; no Supabase project is contacted.
// Install dev-only runtime: npm install --prefix .local/pglite --no-audit --no-fund @electric-sql/pglite@0.6.4
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { PGlite } from '../.local/pglite/node_modules/@electric-sql/pglite/dist/index.js';

const sql = await readFile(new URL('../supabase/firangi_fresh_setup.sql', import.meta.url), 'utf8');
const db = new PGlite();
const alice = '5d5d8b11-843c-40b1-83a3-c99a6dd43e4b';
const bob = '1134c77d-afc7-4d07-966d-c7018e286d0b';
try {
  // Minimal Supabase stand-ins; actual Supabase permissions and auth internals
  // require separate integration testing against a disposable project.
  await db.exec(`
    create role anon nologin;
    create role authenticated nologin;
    create schema auth;
    create table auth.users (id uuid primary key, raw_user_meta_data jsonb);
    create function auth.uid() returns uuid language sql stable
      as $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
    grant usage on schema auth to anon, authenticated;
    grant execute on function auth.uid() to anon, authenticated;
  `);
  await db.exec(sql);
  await db.query('insert into auth.users (id, raw_user_meta_data) values ($1, $2::jsonb), ($3, $4::jsonb)',
    [alice, JSON.stringify({ role: 'owner', is_owner: true }), bob, '{}']);
  assert.equal((await db.query('select count(*)::int as count from public.firangi_profiles')).rows[0].count, 2);
  assert.equal((await db.query('select count(*)::int as count from firangi_private.owner_account')).rows[0].count, 0);

  await db.exec('set role authenticated');
  await db.query("select set_config('request.jwt.claim.sub', $1, false)", [alice]);
  assert.deepEqual((await db.query('select id::text from public.firangi_profiles')).rows.map(r => r.id), [alice]);
  assert.equal((await db.query("update public.firangi_profiles set display_name = 'Alice' where id = $1", [alice])).affectedRows, 1);
  assert.equal((await db.query("update public.firangi_profiles set display_name = 'changed' where id = $1", [bob])).affectedRows, 0);
  await assert.rejects(db.query('update public.firangi_profiles set id = $1 where id = $2', [bob, alice]));
  await assert.rejects(db.query('insert into firangi_private.owner_account (user_id) values ($1)', [alice]));
  await assert.rejects(db.query('select * from firangi_private.owner_account'));
  await assert.rejects(db.query('delete from public.firangi_profiles where id = $1', [alice]));
  await assert.rejects(db.query('update public.firangi_profiles set age = 121 where id = $1', [alice]));
  await db.query("select set_config('request.jwt.claim.sub', $1, false)", [bob]);
  assert.deepEqual((await db.query('select id::text from public.firangi_profiles')).rows.map(r => r.id), [bob]);
  assert.equal((await db.query('select display_name from public.firangi_profiles')).rows[0].display_name, null);
  await db.exec('reset role');
  await db.exec('set role anon');
  await assert.rejects(db.query('select * from public.firangi_profiles'));
  await db.exec('reset role');

  // An admin may assign one actual Auth user, never an arbitrary nonexistent id.
  await assert.rejects(db.query("insert into firangi_private.owner_account (user_id) values ('00000000-0000-4000-8000-000000000000')"));
  await db.query('insert into firangi_private.owner_account (user_id) values ($1)', [alice]);
  await assert.rejects(db.query('insert into firangi_private.owner_account (user_id) values ($1)', [bob]));
  await assert.rejects(db.query('delete from auth.users where id = $1', [alice]));

  // Reapplication fails, preserving the existing objects and user rows.
  await assert.rejects(db.exec(sql));
  await db.exec('rollback');
  assert.equal((await db.query('select count(*)::int as count from public.firangi_profiles')).rows[0].count, 2);
  console.log('Supabase fresh schema: local role, RLS, owner, trigger and rerun checks passed.');
} finally {
  await db.close();
}
