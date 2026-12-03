#!/usr/bin/env node
/**
 * Laptop mirror of scripts/phone/watch.sh: same signal, same trace format, for
 * when the phone is busy, offline or out of charge. Only records when the
 * signal changes, and gzips the two upstream payloads for each change.
 *
 * Usage: node scripts/watch.mjs <id> <from HH:MM> <to HH:MM> <YYYY-MM-DD> [base=300] [fast=60] [burst=900]
 * Output: $CAPTURE_DIR (default .analysis/laptop) with trace/, raw/<id>/, log/, run/.
 */
import { appendFileSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';

const [id, from, to, date, baseArg, fastArg, burstArg] = process.argv.slice(2);

if (!id || !from || !to || !date) {
	console.error('usage: node scripts/watch.mjs <id> <from HH:MM> <to HH:MM> <YYYY-MM-DD> [base] [fast] [burst]');
	process.exit(2);
}

const DIR = process.env.CAPTURE_DIR || '.analysis/laptop';
const BASE = Math.max(15, Number(baseArg || 300));
const FAST = Math.max(5, Number(fastArg || 60));
const BURST = Math.max(1, Number(burstArg || 900));
const UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36';

for (const sub of ['trace', join('raw', id), 'log', 'run']) mkdirSync(join(DIR, sub), { recursive: true });

const log = (text) => appendFileSync(join(DIR, 'log', `${id}.log`), `${new Date().toTimeString().slice(0, 8)} ${text}\n`);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const at = (time) => new Date(`${date}T${time}:00+05:30`).getTime();
const start = at(from);
const end = at(to);

writeFileSync(join(DIR, 'run', `${id}.pid`), String(process.pid));

async function getJson(endpoint) {
	try {
		const response = await fetch(`https://www.cricbuzz.com/api/mcenter/${endpoint}/${id}`, {
			headers: { 'User-Agent': UA, Accept: 'application/json', Connection: 'close' },
			signal: AbortSignal.timeout(15000),
		});

		return response.ok ? await response.json() : null;
	} catch {
		return null;
	}
}

try {
	const wait = start - Date.now();

	if (wait > 0) {
		log(`sleeping ${Math.round(wait / 60000)} min until ${from}`);
		await sleep(wait);
	}

	log(`watching ${id} until ${to} base ${BASE}s fast ${FAST}s`);

	let cadence = BASE;
	let burstEnd = 0;
	let lastSig = '';
	let lastState = '';

	while (Date.now() < end) {
		const stamp = Math.floor(Date.now() / 1000);
		const [livescoreJson, scorecardJson] = await Promise.all([getJson('livescore'), getJson('scorecard')]);

		if (livescoreJson && scorecardJson) {
			const header = scorecardJson.matchHeader || {};
			const state = String(header.state || '');
			const status = String(header.status || '');
			const card = Array.isArray(scorecardJson.scoreCard) ? scorecardJson.scoreCard : [];
			const detail = card.at(-1)?.scoreDetails || {};
			const inningsId = livescoreJson.miniscore?.inningsId ?? '-';
			const sig = `${state}|${inningsId}|${detail.runs ?? '-'}/${detail.wickets ?? '-'}|${detail.overs ?? '-'}|${status}`;

			if (sig !== lastSig) {
				appendFileSync(join(DIR, 'trace', `${id}.jsonl`), `${stamp} ${sig}\n`);
				writeFileSync(join(DIR, 'raw', id, `${stamp}-ls.json.gz`), gzipSync(JSON.stringify(livescoreJson)));
				writeFileSync(join(DIR, 'raw', id, `${stamp}-sc.json.gz`), gzipSync(JSON.stringify(scorecardJson)));
				log(sig);
				lastSig = sig;

				if (state !== lastState && lastState) {
					cadence = FAST;
					burstEnd = Date.now() + BURST * 1000;
					log(`state ${lastState} -> ${state}, ${FAST}s for ${BURST}s`);
				}

				lastState = state;
			}
		}

		if (burstEnd && Date.now() >= burstEnd) {
			cadence = BASE;
			burstEnd = 0;
			log(`burst over, back to ${BASE}s`);
		}

		await sleep(cadence * 1000);
	}

	log('window closed');
} finally {
	rmSync(join(DIR, 'run', `${id}.pid`), { force: true });
}
