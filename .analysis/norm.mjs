import { readFileSync } from 'node:fs';
import { buildMatch } from '../src/v2/match.js';

const [lsPath, scPath] = process.argv.slice(2);
const ls = JSON.parse(readFileSync(lsPath, 'utf8'));
const sc = JSON.parse(readFileSync(scPath, 'utf8'));

const match = buildMatch({
	header: sc?.matchHeader ?? null,
	scorecardJson: sc,
	livescoreJson: ls,
	baseUrl: 'https://example.test/v2',
	hasScorecard: true,
});

const pick = (m) => ({
	id: m.id,
	state: m.state,
	shortStatus: m.shortStatus,
	status: m.status,
	format: m.format,
	teams: (m.teams || []).map((t) => ({ name: t.name, score: t.score, innings: t.innings })),
	wp: m.wp ?? null,
	toss: m.toss ?? null,
	dayNumber: m.dayNumber ?? null,
	startTime: m.startTime,
	endTime: m.endTime,
});
console.log(JSON.stringify(pick(match), null, 2));
