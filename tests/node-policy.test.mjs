// Contract tests for scripts/node-policy.mjs. Run: node --test tests/node-policy.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { check, communityTypes, nativeForUrl } from '../scripts/node-policy.mjs';

const n = (name, type, parameters = {}) => ({ name, type, parameters });

test('native nodes pass; sticky notes are not counted', () => {
  const r = check({ nodes: [n('A', 'n8n-nodes-base.set'), n('B', '@n8n/n8n-nodes-langchain.agent'), n('S', 'n8n-nodes-base.stickyNote')] });
  assert.deepEqual(r.errors, []);
  assert.equal(r.summary.nodes, 2);
});

test('community node: error without an exception, clean with one or with the policy file', () => {
  const wf = { nodes: [n('Erp', 'n8n-nodes-acme-erp.acmeErp')] };
  assert.equal(check(wf).errors[0].rule, 'community-node');
  wf.nodePolicy = { exceptions: [{ node: 'Erp', rule: 'community-node', reason: 'reviewed by the security team', approvedBy: 'J. Doe' }] };
  assert.deepEqual(check(wf).errors, []);
  assert.deepEqual(check({ nodes: wf.nodes }, { 'n8n-nodes-acme-erp.acmeErp': {} }).errors, []);
});

test('HTTP Request to a host a native node covers, and HTTP from Code', () => {
  const r = check({ nodes: [
    n('H', 'n8n-nodes-base.httpRequest', { url: 'https://slack.com/api/chat.postMessage' }),
    n('Ok', 'n8n-nodes-base.httpRequest', { url: 'https://api.example.com/x' }),
    n('C', 'n8n-nodes-base.code', { jsCode: "await this.helpers.httpRequest({ url: 'https://x.io' })" }),
  ] });
  assert.deepEqual(r.errors.map((e) => `${e.rule}:${e.node}`), ['http-native-available:H', 'code-http:C']);
  assert.equal(nativeForUrl('https://www.googleapis.com/drive/v3/files').label, 'Google Drive');
  assert.equal(nativeForUrl('https://www.googleapis.com/other'), null);
});

test('invalid and stale exceptions', () => {
  const r = check({ nodes: [n('A', 'n8n-nodes-base.set')], nodePolicy: { exceptions: [
    { node: 'A', reason: 'short', approvedBy: 'x' },
    { node: 'Gone', reason: 'a reason long enough', approvedBy: 'x' },
  ] } });
  assert.equal(r.errors[0].rule, 'exception-invalid');
  assert.equal(r.warnings[0].rule, 'exception-stale');
});

test('communityTypes finds non-native node types in a payload', () => {
  assert.deepEqual(communityTypes({ nodes: [{ type: 'n8n-nodes-base.set' }, { type: '@acme/n8n-nodes-erp.erp' }, { type: 'n8n-nodes-mcp.mcpClient' }] }), ['@acme/n8n-nodes-erp.erp', 'n8n-nodes-mcp.mcpClient']);
  assert.deepEqual(communityTypes({ type: 'json', nodes: [{ type: '@n8n/n8n-nodes-langchain.agent' }] }), []);
});
