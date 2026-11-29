import { env, createExecutionContext, waitOnExecutionContext, SELF } from 'cloudflare:test';
import { describe, it, expect } from 'vitest';
import worker from '../src';

// The worker only serves /matches, /matches/:id and /team-icon/:id/:name;
// anything else is a 404 JSON error.
describe('unknown route', () => {
	it('returns 404 (unit style)', async () => {
		const request = new Request('http://example.com/');
		const ctx = createExecutionContext();
		const response = await worker.fetch(request, env, ctx);
		await waitOnExecutionContext(ctx);
		expect(response.status).toBe(404);
		expect(await response.text()).toMatchInlineSnapshot(`"{\"success\":false,\"error\":\"Route Not Found\"}"`);
	});

	it('returns 404 (integration style)', async () => {
		const response = await SELF.fetch('http://example.com/');
		expect(response.status).toBe(404);
		expect(await response.text()).toMatchInlineSnapshot(`"{\"success\":false,\"error\":\"Route Not Found\"}"`);
	});
});
