// List the LangChain tool nodes of this n8n install that an AI Agent 3.x cannot call: supplyData without execute.
// Runs inside the n8n container: node /tmp/tool_execute_probe.js
const { execSync } = require('child_process');
const path = require('path');

const files = execSync("find / -path '*nodes-langchain/dist/nodes/*' -name 'Tool*.node.js' -not -path '/proc/*' 2>/dev/null || true")
  .toString().trim().split('\n').filter(Boolean);
const rows = [];
for (const file of files) {
  try {
    const mod = require(file);
    const cls = mod[path.basename(file, '.node.js')] || Object.values(mod).find((v) => typeof v === 'function');
    const o = new cls();
    const versions = o.nodeVersions ? Object.entries(o.nodeVersions) : [[String([].concat(o.description.version).join('/')), o]];
    for (const [v, impl] of versions) {
      rows.push({ node: path.basename(file, '.node.js'), version: v, supplyData: typeof impl.supplyData === 'function', execute: typeof impl.execute === 'function' });
    }
  } catch (e) {
    rows.push({ node: path.basename(file, '.node.js'), error: String(e.message).slice(0, 80) });
  }
}
const broken = rows.filter((r) => r.supplyData && !r.execute);
console.log(`tool node files: ${files.length}, versions checked: ${rows.filter((r) => !r.error).length}, could not load: ${rows.filter((r) => r.error).length}`);
console.log('supplyData without execute:', broken.length ? broken.map((r) => `${r.node} v${r.version}`).join(', ') : 'none');
