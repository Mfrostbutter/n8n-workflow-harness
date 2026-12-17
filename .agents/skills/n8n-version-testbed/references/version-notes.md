# Version notes

Observed on throwaway containers on 2026-11-26 to 2026-11-29. Each line says how it was learned:
**run** (seen on the instance), **image** (read from the image), **source** (read from n8n's code or
docs, not run). Re-check when a version moves; add the date.

## Standing an instance up

| Finding | Versions | How |
|---|---|---|
| `/healthz` answers `ok` before the REST routes exist. In that window `POST /rest/owner/setup` returns 200 with the editor's HTML and creates nothing. Wait for JSON from `/rest/settings` | 3.4.1 | run |
| `/rest/settings` without a session is the public subset and has no `versionCli`. Read the version with `n8n --version` in the container | 3.4.1 | run |
| The session cookie is `Secure`; over http a script has to carry `n8n-auth` by hand | 2.44.2 to 3.4.1 | run |
| Owner setup, login and API key minting use the same REST paths (`/rest/owner/setup`, `/rest/login`, `/rest/api-keys`) | 2.44.2, 2.48.6, 3.4.1 | run |
| API key scopes offered to the owner: 108 on 2.44.2, 121 on 3.4.1 | | run |
| `docker.n8n.io` refuses unauthenticated pulls on a rate limit; `ghcr.io/n8n-io/n8n:<version>` carries the same digest | 3.4.1 | run |
| n8n 3 is published as a container image only; there is no `n8n@3` on npm | 3.x | source |

## Node types

| Finding | How |
|---|---|
| The two node packages hold 571 node types in 2.44.2 and 539 in 3.4.1; 450 credential types in both | image |
| The editor on 3.4.1 serves 892 node types and 527 credential types (`/types/nodes.json`, `/types/credentials.json`): the packages plus generated Tool and human-review variants (`httpRequestTool`, `notionTool`, `slackHitlTool`) and 79 `@n8n/mcp-registry` nodes. A check against the packages alone flags those as missing; `testbed.sh types` reads the editor lists | run |
| In 2.44.2 and gone in 3.4.1 (37): aiTransform, langchain code, cron, documentBinaryInputLoader, documentGithubLoader, documentJsonInputLoader, function, functionItem, htmlExtract, iCal, interval, itemLists, lmOpenAi, manualChatTrigger, memoryChatRetriever, memoryMotorhead, memoryZep, moveBinaryData, openAi, openAiAssistant, orbit, readBinaryFile, readBinaryFiles, readPDF, toolHttpRequest, toolSerpApi, vectorStoreInMemoryInsert, vectorStoreInMemoryLoad, vectorStorePineconeInsert, vectorStorePineconeLoad, vectorStoreSupabaseInsert, vectorStoreSupabaseLoad, vectorStoreZep, vectorStoreZepInsert, vectorStoreZepLoad, workflowTrigger, writeBinaryFile | image |
| New in 3.4.1: agentChannelApproval, agentDecisionResponse, agentDecisionTrigger, lmChatCustomEndpoint, memoryLakebaseChat | image |
| The 3.4.1 image still lists AI Agent 1 to 1.9 and Edit Image 1 and 1.1, although v3 runs Agent below 2 with version 2 behaviour and removes Edit Image below 2. A type list alone misses both; `check_workflows.py --v3` has a rule for each | image, source |

## Behaviour

| Finding | Versions | How |
|---|---|---|
| A Basic LLM Chain with an error output (`onError: continueErrorOutput`) loses the paired item, and the first later node that reads `$('Node').item` fails with "Paired item data ... is unavailable". One output plus an If node works on every version | fails on 2.44.2, works from 2.46.0 | run on 2.44.2 and 2.48.6; boundary from source |
| A build made of Schedule or Webhook trigger, HTTP Request 4.3, Set 3.4, If 2.3, Switch 3.2, Merge 3, Split Out, Remove Duplicates 2, Data Table 1, Extract from File 1, Code 2, Execute Sub-workflow 1.2 (database source), Basic LLM Chain 1.7 and Structured Output Parser 1.3 imported and ran unchanged on all three | 2.44.2, 2.48.6, 3.4.1 | run |
| "Always Output Data" on a Data Table read (one output): no difference seen | 2.44.2 to 3.4.1 | run |
| v3 workflow-level changes (`$getPairedItem`, `$evaluateExpression`, sub-workflow sources, Always Output Data on multi-output nodes, Gmail Trigger, embedded chat, Slack Trigger secret) | 3.x | source; only the fixture, no real workflow of ours hit one |
| Code node task timeout default drops from 300 s to 60 s | 3.x | image |

## Not covered

Queue mode on any of the three, Postgres, external task runners, community nodes, and n8n 1.x.
