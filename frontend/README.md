# Aegis frontend

The React, TypeScript and Vite client lives in `frontend/`. See [Core integration and testing](../doc/27-core-integration.md) for the live service, requirements, tested scope and remaining gaps.

From this directory with Node 24 and npm 11, run the following commands. The build must precede the production isolation test.

~~~sh
npm ci
npm run typecheck
npx tsc --noEmit -p tsconfig.test.json
npm run build
npm test -- --maxWorkers=2
npm run preview
~~~

For development use `npm run dev`. Both modes use [the split build configuration](vite.split.config.ts), history routing and a loopback proxy from /api to Django on 127.0.0.1 port 8000. Use /api/v1 as the service base. A static host needs the same API forwarding and an SPA fallback for other page URLs. The preview server is for local testing. Keep secrets and clinical content out of public build variables.

The real build produces `dist/index.html` and lazy assets. It disables harness links and public directory copying. Keep the separate harness and pre-integration [design handover](docs/HANDOVER.md) for isolated UI testing only. The live endpoint mappings in [live.ts](src/service/live.ts) supersede those proposals. The opt-in browser test is launched by Django, never directly against a user's data.
