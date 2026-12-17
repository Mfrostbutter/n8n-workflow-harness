// Print every node type with its versions, and every credential type, that this n8n install ships. JSON on stdout.
// Runs inside the n8n container: node /tmp/dump_node_types.js
const fs = require('fs');
const { execSync } = require('child_process');

const find = (leaf) =>
  execSync(`find / -path '*/dist/types/${leaf}' -not -path '/proc/*' 2>/dev/null || true`).toString().trim().split('\n').filter(Boolean);

const nodes = {};
for (const file of find('nodes.json')) {
  const pkg = file.includes('nodes-langchain') ? '@n8n/n8n-nodes-langchain' : file.includes('n8n-nodes-base') ? 'n8n-nodes-base' : null;
  if (!pkg) continue;
  for (const d of JSON.parse(fs.readFileSync(file, 'utf8'))) {
    const key = `${pkg}.${d.name}`;
    nodes[key] = [...new Set([...(nodes[key] || []), ...[].concat(d.version)])].sort((a, b) => a - b);
  }
}
const credentials = new Set();
for (const file of find('credentials.json')) {
  for (const c of JSON.parse(fs.readFileSync(file, 'utf8'))) credentials.add(c.name);
}
console.log(JSON.stringify({ nodes, credentials: [...credentials].sort() }));
