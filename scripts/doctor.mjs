// Verifies a working directory is set up correctly: environment, instance
// reachability, API capability, and repo state. Run it when something feels
// wrong before assuming a workflow is broken.
//
// Usage: node tools/doctor.mjs [env]
import { existsSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { KIT_DIR, loadEnv, resolveTarget, api, classifyNetworkError, proxyEnv, privateAddress, isWorkflowFile } from './lib.mjs';

const envName = process.argv[2] ?? 'dev';
let problems = 0;
const ok = (m) => console.log(`  ok    ${m}`);
const bad = (m, fix) => { console.log(`  FAIL  ${m}`); if (fix) console.log(`        -> ${fix}`); problems += 1; };
const note = (m) => console.log(`  note  ${m}`);

await main();

// exitCode, not exit(): let the process end on its own so no in-flight socket
// handle is torn down mid-close.
console.log();
console.log(problems === 0 ? 'RESULT: ok' : `RESULT: ${problems} problem${problems === 1 ? '' : 's'} above`);
process.exitCode = problems ? 1 : 0;

async function main() {
  console.log(`doctor: ${KIT_DIR}\n`);

  // --- 1. Runtime
  console.log('runtime');
  const major = Number(process.versions.node.split('.')[0]);
  if (major >= 24) ok(`node ${process.versions.node}`);
  else bad(`node ${process.versions.node} is below the floor`, 'the harness needs Node 24: isolated-vm (via @n8n/expression-runtime) ships prebuilt binaries for that line only');

  // --- 2. Environment
  console.log('\nenvironment');
  loadEnv();
  if (existsSync(join(KIT_DIR, '.env'))) ok('.env present');
  else bad('.env missing', 'cp .env.example .env, then fill it');

  const up = envName.toUpperCase();
  // `||`, not `??`: a template .env leaves N8N_API_URL_DEV= blank, and blank must fall through.
  const url = process.env[`N8N_API_URL_${up}`] || process.env.N8N_API_URL;
  const key = process.env[`N8N_API_KEY_${up}`] || process.env.N8N_API_KEY;
  if (url) ok(`URL for "${envName}": ${url}`);
  else bad(`no URL for "${envName}"`, `set N8N_API_URL_${up} or N8N_API_URL`);
  if (key) ok(`API key for "${envName}": present (${key.length} chars)`);
  else bad(`no API key for "${envName}"`, `set N8N_API_KEY_${up} or N8N_API_KEY`);

  // Proxy and CA variables: names and lengths only, never values.
  const px = proxyEnv();
  const pxNames = Object.keys(px);
  if (pxNames.length) ok(`proxy/TLS variables: ${pxNames.map((k) => `${k} (${px[k]} chars)`).join(', ')}`);
  else ok('no proxy or CA variables set (direct connection)');
  if (process.env.NODE_TLS_REJECT_UNAUTHORIZED === '0') {
    bad('NODE_TLS_REJECT_UNAUTHORIZED=0 turns off certificate checks for the whole process', 'remove it; put the CA bundle in NODE_EXTRA_CA_CERTS=<file.pem>, or set NODE_USE_SYSTEM_CA=1 when the CA is in the OS trust store (both before Node starts)');
  }
  if (process.env.NODE_USE_SYSTEM_CA === '1') ok('NODE_USE_SYSTEM_CA=1: certificates in the OS trust store are accepted');
  const proxyVar = pxNames.find((k) => /^https?_proxy$/i.test(k));
  if (proxyVar && !process.env.NODE_USE_ENV_PROXY) {
    note(`${proxyVar} is set but the toolkit's fetch ignores it until NODE_USE_ENV_PROXY=1 (the MCP server follows it on its own)`);
  }

  // A prod key in the active slot is a footgun: every default-target command
  // would hit production.
  if (process.env.N8N_API_URL && process.env.N8N_API_URL_PROD &&
      process.env.N8N_API_URL === process.env.N8N_API_URL_PROD) {
    note('the ACTIVE target is production. Every default command writes there. Intentional?');
  }

  // Nothing below can run without a target. Stop here rather than reporting
  // misleading failures about an instance we were never told how to reach.
  if (!url || !key) return;

  // --- 3. Instance
  console.log('\ninstance');
  const target = resolveTarget(envName);

  // n8n-mcp's SSRF guard runs on the managed server only; the toolkit below never sees it.
  const mode = process.env.WEBHOOK_SECURITY_MODE || 'permissive';
  const priv = await privateAddress(url);
  if (priv && mode !== 'permissive') {
    bad(`the managed n8n MCP server will refuse ${priv} (WEBHOOK_SECURITY_MODE=${mode} blocks private and loopback addresses)`, 'unset WEBHOOK_SECURITY_MODE or set it to permissive. Every n8n_* tool fails with "SSRF protection" until then; this toolkit is unaffected.');
  } else {
    ok(`managed server SSRF mode: ${mode}${process.env.WEBHOOK_SECURITY_MODE ? '' : ' (launcher default)'}${priv ? `, ${priv} is a private address and allowed` : ''}`);
  }

  const probe = await api(target, '/workflows?limit=1', { timeoutMs: 15000 });
  // A reachable instance with no workflows has nothing to export.
  const emptyInstance = probe.status === 200 && Array.isArray(probe.body?.data) && probe.body.data.length === 0;
  if (probe.status === 200) {
    ok(emptyInstance ? 'reachable and authenticated (0 workflows)' : 'reachable and authenticated');
  } else if (probe.status === 0) {
    bad(`unreachable (${probe.error ?? 'no response'})`, classifyNetworkError(probe.error));
  } else if (probe.status === 401 || probe.status === 403) {
    bad(`API key rejected (${probe.status})`, 'key expired or revoked, or the instance encryption key changed');
  } else if (probe.status === 404) {
    bad('public API returned 404', 'the public API may be disabled on this instance');
  } else {
    bad(`unexpected HTTP ${probe.status}`);
  }

  if (probe.status === 200) {
    // Capability probe: several operations need endpoints that are not always
    // present or permitted.
    for (const [label, path] of [
      ['executions', '/executions?limit=1'],
      ['credential schema', '/credentials/schema/httpBasicAuth'],
    ]) {
      const r = await api(target, path, { timeoutMs: 10000 });
      if (r.status === 200) ok(`${label} readable`);
      else note(`${label} returned HTTP ${r.status} (some operations will be unavailable)`);
    }
  }

  // --- 4. Repo state
  console.log('\nrepo');
  const wfDir = join(KIT_DIR, 'workflows', envName);
  if (existsSync(wfDir)) {
    const n = readdirSync(wfDir).filter(isWorkflowFile).length;
    if (n > 0) ok(`workflows/${envName}/ has ${n} exported workflow${n === 1 ? '' : 's'}`);
    else if (emptyInstance) ok(`workflows/${envName}/ is empty and so is the instance: nothing to snapshot yet`);
    else note(`workflows/${envName}/ is empty. Run export-all to create a rollback point.`);
  } else if (emptyInstance) {
    ok(`no workflows/${envName}/ directory and no workflows on the instance: nothing to snapshot yet`);
  } else {
    note(`no workflows/${envName}/ directory yet. Run export-all.`);
  }

  if (existsSync(join(KIT_DIR, '.git'))) ok('git repository present (rollback is possible)');
  else bad('not a git repository', 'git init. Without git there is no undo for any change.');

  if (existsSync(join(KIT_DIR, '.gitignore'))) ok('.gitignore present');
  else bad('.gitignore missing', '.env would be committable. Add one before anything else.');
}
