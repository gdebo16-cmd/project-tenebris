import compression from 'compression';
import express from "express";
import connectPgSimple from 'connect-pg-simple';
import pool from './db.js';
import apiRoutes from './routes/api.js';
import session from "express-session"; //import use of per-session structure
import path from "path";
import { fileURLToPath } from "url";
import { createServer } from "http";
import { Server } from "socket.io";
import { serverTiming } from './timing.js';
import { webpPictures, cacheHeaders } from './webpPictures.js';


const app = express();
const PgStore = connectPgSimple(session);
const store = new PgStore({
	pool, createTableIfMissing: true,
	// No database write on every request just to push the session's expiry back.
	// Nothing changes for players: the cookie isn't rolling (rolling is off), so a login lasts
	// maxAge from when the session was last saved either way; touch only moved the database row's date.
	disableTouch: true,
});

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const clientDist = path.join(__dirname, "..", "..", "web", "dist");

app.set("trust proxy", 1);

const sessionMiddleware = session({               //defines security and rule set of each session
	secret: process.env.SESSION_SECRET,
	cookie: { maxAge: 300000000,
		secure: process.env.NODE_ENV === "production",
		sameSite: "lax"
	},
	resave: false,
	saveUninitialized: false, store,
});

app.use(serverTiming); // first, so the session's database read is in the number
app.use(compression()); // gzip every response, including /api/content

// The site's files (pictures, the built code) before the session: they're the same for everyone, so they don't need
// a database read to find out who's asking. Pictures go as WebP where there's a copy (webpPictures.js).
app.use(webpPictures(clientDist));
app.use(express.static(clientDist, { setHeaders: cacheHeaders }));

app.use(sessionMiddleware);
app.use(express.json()); //to accept JSON strings
app.use(express.urlencoded({ extended: true }));  //to accept forms

app.use('/api', apiRoutes);

app.get('/health', (req, res) => {
  res.json({ ok: true });
});

app.get(/^(?!\/api).*/, (req, res) => {
	res.setHeader('Cache-Control', 'no-cache');      // a deploy reaches everyone on their next visit
	res.sendFile('index.html', { root: clientDist });
});

const server = createServer(app);
const io = new Server(server);
app.set('io', io); // controllers send server-made rolls to a room (monster rolls -> campaign:<id>:dm)

io.engine.use(sessionMiddleware);

// Which hex side is up on each tale's TV (step 20 P3: the phone remote's pad follows it). Kept in memory: a restart
// forgets it until the TV's camera next turns, and the phones use the default (north up) meanwhile.
const tvUp = new Map();

io.on('connection', (socket) => {
	const userId = socket.request.session?.userId;
	if (!userId) return socket.disconnect(true);
	console.log(`User ${userId} connected`);
	socket.join(`user:${userId}`);     // questions for this person alone: "use your reaction?" (turn economy E2b)
	socket.on('join-sheet', async (characterId) => {
		const { rows } = await pool.query(
			`SELECT cm.campaign_id, ch.name
			FROM campaign_members cm
			JOIN characters ch ON ch.id = cm.character_id
			WHERE cm.character_id = $1 AND ch.user_id = $2`,
			[Number(characterId), userId]
		);
		socket.data.characterId = Number(characterId);
		socket.data.characterName = rows[0]?.name;
		rows.forEach((r) => socket.join(`campaign:${r.campaign_id}`));
		console.log(`character ${characterId} joined`, rows.map((r) => r.campaign_id));
	});
	// The DM page and the monster sheet: join a campaign's room (any member) and, for the DM, its DM room,
	// where the server sends monster rolls. Players never join the DM room.
	// opts.view 'players' (turn economy E6): the DM's TV screen. It joins as a player would, and leaves the DM room, so
	// the table news it gets is the players' (their fog, no monster numbers) and no DM-only question reaches it.
	socket.on('join-campaign', async (campaignId, opts) => {
		const campId = Number(campaignId);
		if (!Number.isInteger(campId)) return;
		const { rows } = await pool.query(
			`SELECT role FROM campaign_members WHERE campaign_id = $1 AND user_id = $2`, [campId, userId]);
		if (!rows[0]) return;
		socket.join(`campaign:${campId}`);
		if (rows[0].role === 'dm' && opts?.view !== 'players') socket.join(`campaign:${campId}:dm`);
		else socket.leave(`campaign:${campId}:dm`);
		if (rows[0].role === 'dm') (socket.data.dmOf ??= new Set()).add(campId);
		if (tvUp.has(campId)) socket.emit('tv-up', { up: tvUp.get(campId) });   // a phone that joins gets the TV's way up at once
	});
	// The phone remote's pad (step 20 P3): the DM's TV says which hex side points up on its screen (0-5, HEX_DIRECTIONS
	// in @tenebris/rules), and every phone at the table turns its arrows to match.
	socket.on('tv-up', async (campaignId, up) => {
		const campId = Number(campaignId);
		if (!Number.isInteger(campId) || !Number.isInteger(up) || up < 0 || up > 5) return;
		// only the tale's DM (the TV is the DM's screen); the first one can come before join-campaign has finished
		if (!socket.data.dmOf?.has(campId)) {
			const { rows } = await pool.query(
				`SELECT 1 FROM campaign_members WHERE campaign_id = $1 AND user_id = $2 AND role = 'dm'`, [campId, userId]);
			if (!rows[0]) return;
			(socket.data.dmOf ??= new Set()).add(campId);
		}
		if (tvUp.get(campId) === up) return;
		tvUp.set(campId, up);
		io.to(`campaign:${campId}`).emit('tv-up', { up });
	});
	socket.on('roll', (label) => {
		if (!socket.data.characterId || typeof label !== 'string') return;
		const roll = {
			characterId: socket.data.characterId,
			name: socket.data.characterName,
			label: label.slice(0, 300),
			at: Date.now(),
		};
		for (const room of socket.rooms) {
			if (room.startsWith('campaign:') && !room.endsWith(':dm')) socket.to(room).emit('roll', roll);
		}
	});
});


server.listen(process.env.PORT || 3000, () => {
	console.log(`App is running on http://localhost:${process.env.PORT || 3000}`);
});


