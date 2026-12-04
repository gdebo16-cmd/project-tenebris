import { Pool } from 'pg';

// One pool of database connections for the whole server.
// The time limits turn a hang into an error. Neon puts the database to sleep and drops idle connections, and without
// limits a request could wait forever on a dead one (a page stuck on its loader). With them it fails, and the page's
// own retry tries again on a fresh connection.
const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  ssl: { rejectUnauthorized: false },
  connectionTimeoutMillis: 10_000,  // waiting for a free (or new) connection: give up after 10 s (the default waits forever)
  query_timeout: 30_000,            // one query: give up after 30 s (a token move has been seen near 20 s in tests)
  keepAlive: true,                  // keep idle connections from going silently dead
  // Keep idle connections for 5 minutes (the default closes them after 10 s). In play, moves come seconds or minutes
  // apart, and opening a new connection to Neon costs about a quarter of a second each: a move asks for several things
  // at once, so after every pause it paid that again (Gabriel, 2026-12-03: performance is a core rule).
  idleTimeoutMillis: 5 * 60_000,
});

// A connection that dies while sitting idle (Neon closing it) is reported here. Without a listener Node treats it as
// an unhandled error and the whole server crashes; the pool already drops that connection and makes a new one.
pool.on('error', (err) => {
  console.error('Database connection dropped while idle:', err.message);
});

export default pool;
