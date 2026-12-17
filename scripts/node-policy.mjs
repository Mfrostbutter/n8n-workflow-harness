// Node policy check: native n8n nodes first. Node built-ins only, offline.
//
// Usage: node scripts/node-policy.mjs <workflow.json | dir>... [--policy <node-policy.json>] [--json]
// Prints a summary per workflow, the findings, then RESULT: ok or RESULT: <n> finding(s).
// Exit 0 clean, 1 an error-level finding, 2 cannot run. deploy.mjs runs it as a gate.
//
// Rules
//   community-node         a node type n8n does not ship needs a recorded exception
//                          or an entry in deploy/node-policy.json
//   http-native-available  an HTTP Request (or HTTP Request Tool) node calls a host a
//                          native node covers
//   code-http              a Code node or Custom Code Tool makes an HTTP call
//   exception-invalid      an exception without node, reason or approvedBy
//   exception-stale        an exception names a node the workflow lacks (warning)
//
// Exceptions live in the workflow JSON next to "project" and "folder":
//   "nodePolicy": {"exceptions": [{"node": "PostToLegacyErp", "rule": "community-node",
//     "reason": "...", "approvedBy": "...", "date": "2026-10-14"}]}
// A repo-wide allowlist: deploy/node-policy.json {"allowedNodeTypes": {"<type>": {...}}}.
// Resolved from --policy, N8N_NODE_POLICY, ./deploy/node-policy.json, or a
// deploy/node-policy.json up to three levels above the workflow file.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';

const NATIVE_PREFIXES = ['n8n-nodes-base.', '@n8n/n8n-nodes-langchain.'];
const HTTP_TYPES = ['n8n-nodes-base.httpRequest', 'n8n-nodes-base.httpRequestTool', '@n8n/n8n-nodes-langchain.toolHttpRequest'];
const CODE_TYPES = ['n8n-nodes-base.code', '@n8n/n8n-nodes-langchain.toolCode'];
export const RULES = ['community-node', 'http-native-available', 'code-http'];

// Hosts a native node covers: [host regex, path regex or null, native node, label].
export const NATIVE_HOSTS = [
  [/(^|\.)slack\.com$/, null, 'n8n-nodes-base.slack', 'Slack'],
  [/^api\.github\.com$/, null, 'n8n-nodes-base.github', 'GitHub'],
  [/^gitlab\.com$/, /^\/api\//, 'n8n-nodes-base.gitlab', 'GitLab'],
  [/^api\.notion\.com$/, null, 'n8n-nodes-base.notion', 'Notion'],
  [/^sheets\.googleapis\.com$/, null, 'n8n-nodes-base.googleSheets', 'Google Sheets'],
  [/^(www\.)?googleapis\.com$/, /^\/drive\//, 'n8n-nodes-base.googleDrive', 'Google Drive'],
  [/^(www\.)?googleapis\.com$/, /^\/calendar\//, 'n8n-nodes-base.googleCalendar', 'Google Calendar'],
  [/^(www\.)?googleapis\.com$/, /^\/gmail\//, 'n8n-nodes-base.gmail', 'Gmail'],
  [/^gmail\.googleapis\.com$/, null, 'n8n-nodes-base.gmail', 'Gmail'],
  [/^docs\.googleapis\.com$/, null, 'n8n-nodes-base.googleDocs', 'Google Docs'],
  [/^bigquery\.googleapis\.com$/, null, 'n8n-nodes-base.googleBigQuery', 'Google BigQuery'],
  [/^generativelanguage\.googleapis\.com$/, null, '@n8n/n8n-nodes-langchain.lmChatGoogleGemini', 'Google Gemini'],
  [/^api\.openai\.com$/, null, '@n8n/n8n-nodes-langchain.openAi', 'OpenAI'],
  [/^api\.anthropic\.com$/, null, '@n8n/n8n-nodes-langchain.lmChatAnthropic', 'Anthropic'],
  [/^api\.mistral\.ai$/, null, '@n8n/n8n-nodes-langchain.lmChatMistralCloud', 'Mistral'],
  [/^api\.groq\.com$/, null, '@n8n/n8n-nodes-langchain.lmChatGroq', 'Groq'],
  [/^openrouter\.ai$/, null, '@n8n/n8n-nodes-langchain.lmChatOpenRouter', 'OpenRouter'],
  [/^api\.cohere\.(ai|com)$/, null, '@n8n/n8n-nodes-langchain.lmCohere', 'Cohere'],
  [/^api\.airtable\.com$/, null, 'n8n-nodes-base.airtable', 'Airtable'],
  [/^api\.hubapi\.com$/, null, 'n8n-nodes-base.hubspot', 'HubSpot'],
  [/(^|\.)salesforce\.com$/, null, 'n8n-nodes-base.salesforce', 'Salesforce'],
  [/^api\.trello\.com$/, null, 'n8n-nodes-base.trello', 'Trello'],
  [/^api\.telegram\.org$/, null, 'n8n-nodes-base.telegram', 'Telegram'],
  [/^discord(app)?\.com$/, /^\/api\//, 'n8n-nodes-base.discord', 'Discord'],
  [/^api\.sendgrid\.com$/, null, 'n8n-nodes-base.sendGrid', 'SendGrid'],
  [/^api\.twilio\.com$/, null, 'n8n-nodes-base.twilio', 'Twilio'],
  [/^api\.stripe\.com$/, null, 'n8n-nodes-base.stripe', 'Stripe'],
  [/\.atlassian\.net$/, /^\/rest\/api\//, 'n8n-nodes-base.jira', 'Jira'],
  [/\.atlassian\.net$/, /^\/wiki\//, 'n8n-nodes-base.confluence', 'Confluence'],
  [/^api\.linear\.app$/, null, 'n8n-nodes-base.linear', 'Linear'],
  [/^app\.asana\.com$/, /^\/api\//, 'n8n-nodes-base.asana', 'Asana'],
  [/^api\.clickup\.com$/, null, 'n8n-nodes-base.clickUp', 'ClickUp'],
  [/^api\.monday\.com$/, null, 'n8n-nodes-base.mondayCom', 'monday.com'],
  [/^graph\.microsoft\.com$/, null, 'n8n-nodes-base.microsoft*', 'Microsoft (Outlook, Teams, Excel, OneDrive, SharePoint, To Do)'],
  [/\.zendesk\.com$/, null, 'n8n-nodes-base.zendesk', 'Zendesk'],
  [/\.freshdesk\.com$/, null, 'n8n-nodes-base.freshdesk', 'Freshdesk'],
  [/^api\.pipedrive\.com$/, null, 'n8n-nodes-base.pipedrive', 'Pipedrive'],
  [/\.api\.mailchimp\.com$/, null, 'n8n-nodes-base.mailchimp', 'Mailchimp'],
  [/^api\.intercom\.io$/, null, 'n8n-nodes-base.intercom', 'Intercom'],
  [/\.myshopify\.com$/, null, 'n8n-nodes-base.shopify', 'Shopify'],
  [/\.supabase\.co$/, null, 'n8n-nodes-base.supabase', 'Supabase'],
  [/^api\.todoist\.com$/, null, 'n8n-nodes-base.todoist', 'Todoist'],
  [/^api\.box\.com$/, null, 'n8n-nodes-base.box', 'Box'],
  [/^api\.dropboxapi\.com$/, null, 'n8n-nodes-base.dropbox', 'Dropbox'],
  [/\.amazonaws\.com$/, null, 'n8n-nodes-base.aws*', 'AWS (S3, SES, SNS, SQS, Lambda, DynamoDB, Bedrock)'],
  [/^api\.cloudflare\.com$/, null, 'n8n-nodes-base.cloudflare', 'Cloudflare'],
  [/^(app\.|eu\.)?posthog\.com$/, null, 'n8n-nodes-base.postHog', 'PostHog'],
  [/^api\.calendly\.com$/, null, 'n8n-nodes-base.calendlyTrigger', 'Calendly'],
  [/^api\.hunter\.io$/, null, 'n8n-nodes-base.hunter', 'Hunter'],
  [/^api\.openweathermap\.org$/, null, 'n8n-nodes-base.openWeatherMap', 'OpenWeatherMap'],
];

// Community packages seen in the field and the native node that replaces them.
const COMMUNITY_HINTS = [
  [/^n8n-nodes-mcp\./, '@n8n/n8n-nodes-langchain.mcpClientTool (native MCP Client Tool)'],
  [/^n8n-nodes-(pdf|pdfco|pdf-extract)\./, 'n8n-nodes-base.extractFromFile (Extract from File, PDF operation)'],
  [/^n8n-nodes-document-generator\./, 'n8n-nodes-base.html or an Edit Fields expression'],
  [/^n8n-nodes-text-manipulation\./, 'an expression or n8n-nodes-base.set (Edit Fields)'],
  [/^n8n-nodes-globals\./, 'n8n Variables ($vars) or a Data Table'],
  [/^n8n-nodes-(scrapeninja|firecrawl|scraper)\./, 'n8n-nodes-base.httpRequest with a predefined credential, then n8n-nodes-base.html'],
];

const CODE_HTTP = /(this\.helpers\.httpRequest|\$helpers\.httpRequest|\bfetch\s*\(|\baxios\b|\burllib\.(request|urlopen)|\brequests\.(get|post|put|patch|delete|request)\s*\()/;
const URL_RE = /https?:\/\/([^\s/:"'`<>{}$]+)(?::\d+)?(\/[^\s"'`<>{}?#]*)?/gi;

export const isNative = (type) => NATIVE_PREFIXES.some((p) => String(type).startsWith(p));

function strings(v, out = []) {
  if (typeof v === 'string') out.push(v);
  else if (Array.isArray(v)) v.forEach((x) => strings(x, out));
  else if (v && typeof v === 'object') Object.values(v).forEach((x) => strings(x, out));
  return out;
}

/** The native node that covers a URL in the text, or null. */
export function nativeForUrl(text) {
  for (const m of String(text).matchAll(URL_RE)) {
    const host = m[1].toLowerCase();
    const path = m[2] || '/';
    for (const [h, p, type, label] of NATIVE_HOSTS) if (h.test(host) && (!p || p.test(path))) return { host, type, label };
  }
  return null;
}

const hintFor = (type) => (COMMUNITY_HINTS.find(([rx]) => rx.test(type)) || [])[1] || null;

function findPolicy(explicit, wfPath) {
  if (explicit) return explicit;
  if (process.env.N8N_NODE_POLICY) return process.env.N8N_NODE_POLICY;
  const here = join(process.cwd(), 'deploy', 'node-policy.json');
  if (existsSync(here)) return here;
  let d = dirname(resolve(wfPath));
  for (let i = 0; i < 3; i++) {
    const p = join(d, 'deploy', 'node-policy.json');
    if (existsSync(p)) return p;
    d = dirname(d);
  }
  return null;
}

function loadPolicy(path) {
  if (!path || !existsSync(path)) return { allowed: {}, error: null };
  try {
    const data = JSON.parse(readFileSync(path, 'utf8'));
    let allowed = data.allowedNodeTypes || {};
    if (Array.isArray(allowed)) allowed = Object.fromEntries(allowed.map((t) => [t, {}]));
    return { allowed, error: null };
  } catch (e) {
    return { allowed: {}, error: `policy file ${path} is not valid JSON (${e.message})` };
  }
}

/** Checks one workflow object. Returns {errors, warnings, summary}; a finding is {rule, node, message}. */
export function check(wf, allowedTypes = {}) {
  const errors = [];
  const warnings = [];
  const f = (rule, node, message) => ({ rule, node, message });
  const nodes = (wf.nodes || []).filter((n) => n && typeof n === 'object');
  const names = new Set(nodes.map((n) => n.name || ''));
  const excepted = new Map();
  for (const ex of wf.nodePolicy?.exceptions || []) {
    if (!ex || typeof ex !== 'object') { errors.push(f('exception-invalid', '?', 'exception entries are objects with node, reason, approvedBy')); continue; }
    const node = String(ex.node || '');
    const reason = String(ex.reason || '').trim();
    const approver = String(ex.approvedBy || '').trim();
    const rule = String(ex.rule || '*');
    if (!node || reason.length < 10 || !approver) { errors.push(f('exception-invalid', node || '?', 'an exception needs node, a reason (one sentence) and approvedBy; it is the record a reviewer reads')); continue; }
    if (rule !== '*' && !RULES.includes(rule)) { errors.push(f('exception-invalid', node, `unknown rule '${rule}' (one of ${RULES.join(', ')})`)); continue; }
    if (!names.has(node)) { warnings.push(f('exception-stale', node, 'exception names a node this workflow does not have; remove it')); continue; }
    if (!excepted.has(node)) excepted.set(node, new Set());
    excepted.get(node).add(rule);
  }
  const covered = (name, rule) => { const r = excepted.get(name); return Boolean(r && (r.has('*') || r.has(rule))); };

  const summary = { nodes: 0, native: 0, community: 0, code: 0, httpRequest: 0, excepted: 0 };
  for (const n of nodes) {
    const type = String(n.type || '');
    const name = String(n.name || '?');
    if (type.endsWith('.stickyNote')) continue;
    summary.nodes++;
    const params = n.parameters || {};
    if (!isNative(type)) {
      summary.community++;
      if (covered(name, 'community-node') || type in allowedTypes) { summary.excepted++; continue; }
      const hint = hintFor(type);
      errors.push(f('community-node', name, `'${type}' is not a node n8n ships${hint ? `; native alternative: ${hint}` : ''}. Search the native catalog first (search_nodes). If nothing native covers it, record an exception in nodePolicy.exceptions (reason, approvedBy) or add the package to deploy/node-policy.json after the customer's security review.`));
      continue;
    }
    summary.native++;
    if (HTTP_TYPES.includes(type)) {
      summary.httpRequest++;
      const hit = nativeForUrl(strings(params).join(' '));
      if (hit && covered(name, 'http-native-available')) summary.excepted++;
      else if (hit) errors.push(f('http-native-available', name, `HTTP Request to ${hit.host}: the ${hit.label} node (${hit.type}) covers this service. Use it, or record an exception naming the operation the native node lacks.`));
    } else if (CODE_TYPES.includes(type)) {
      summary.code++;
      const code = String(params.jsCode || params.pythonCode || params.code || '');
      if (CODE_HTTP.test(code) && covered(name, 'code-http')) summary.excepted++;
      else if (CODE_HTTP.test(code)) errors.push(f('code-http', name, 'Code node makes an HTTP call. A Code node cannot use a credential, so the key is either hardcoded or passed as data. Use the HTTP Request node with a credential, or record an exception saying why not.'));
    }
  }
  return { errors, warnings, summary };
}

/** Node types in a payload that n8n does not ship (for the guard). */
export function communityTypes(payload) {
  const s = JSON.stringify(payload ?? {});
  const found = new Set();
  for (const m of s.matchAll(/"type"\s*:\s*"([^"]+\.[A-Za-z0-9_]+)"/g)) {
    const t = m[1];
    if (/^[a-z@][\w@/.-]*\.[A-Za-z]\w*$/.test(t) && !isNative(t) && /n8n-nodes-|^@[\w-]+\/n8n-nodes-/.test(t)) found.add(t);
  }
  return [...found];
}

function runFile(path, policy) {
  let wf;
  try { wf = JSON.parse(readFileSync(path, 'utf8')); } catch (e) {
    return { file: path, errors: [{ rule: 'parse', node: '?', message: `not valid JSON (${e.message})` }], warnings: [], summary: null };
  }
  const { allowed, error } = loadPolicy(findPolicy(policy, path));
  const r = check(wf, allowed);
  if (error) r.errors.unshift({ rule: 'policy', node: '?', message: error });
  return { file: path, name: wf.name, ...r };
}

function main(argv) {
  let policy = null;
  let asJson = false;
  const files = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--policy' && argv[i + 1]) { policy = argv[++i]; continue; }
    if (a === '--json') { asJson = true; continue; }
    if (a.startsWith('--')) { console.error(`unknown flag ${a}`); return 2; }
    if (!existsSync(a)) { console.error(`no such file: ${a}`); return 2; }
    if (statSync(a).isDirectory()) files.push(...readdirSync(a).filter((x) => x.endsWith('.json') && !x.endsWith('.zones.json')).sort().map((x) => join(a, x)));
    else files.push(a);
  }
  if (!files.length) { console.error('usage: node-policy.sh <workflow.json | dir>... [--policy <file>] [--json]'); return 2; }
  const reports = files.map((x) => runFile(x, policy));
  const total = reports.reduce((s, r) => s + r.errors.length, 0);
  if (asJson) { console.log(JSON.stringify({ files: files.length, errors: total, reports }, null, 2)); return total ? 1 : 0; }
  for (const r of reports) {
    const s = r.summary;
    if (s) console.log(`${r.name || r.file}: ${s.nodes} node(s), ${s.native} native, ${s.community} community, ${s.code} code, ${s.httpRequest} http, ${s.excepted} excepted`);
    for (const e of r.errors) console.log(`  ERROR ${e.rule.padEnd(22)} ${e.node}: ${e.message}`);
    for (const w of r.warnings) console.log(`  WARN  ${w.rule.padEnd(22)} ${w.node}: ${w.message}`);
  }
  console.log(total ? `RESULT: ${total} finding(s)` : 'RESULT: ok');
  return total ? 1 : 0;
}

if (process.argv[1] && /node-policy\.mjs$/.test(process.argv[1])) process.exit(main(process.argv.slice(2)));
