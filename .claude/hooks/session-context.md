## n8n workflow harness: active session contract

Target instance for managed (`n8n`) and official (`n8n-official`) MCP calls: **{{TARGET}}**

Twenty-eight n8n skills are installed in this project (`.agents/skills/`, linked into `.claude/skills/`). `using-n8n-mcp-skills` is the
router: invoke it first on any n8n task, then the specialist it points at.
Load the skill BEFORE the action, not after it fails.

Rules that hold for this whole session:

1. `get_node` before setting node parameters. Never configure from memory.
2. `validate_workflow`, then `n8n_get_workflow` and read `connections`.
   Validation passing does not mean the workflow is wired correctly.
3. A 200 response is not proof. Verify with a fresh execution.
4. Secrets go through the n8n credential system. Never a text field, never a
   Set node, never this repo.
5. Dev first. `./scripts/export-all.sh` and commit before changing anything;
   `./scripts/drift-check.sh` before trusting `workflows/`.
6. Every workflow is tagged, in a project, in a folder: `tags`, `project`,
   `folder` in the JSON, `./scripts/organize.sh place` after the create.
   An instance without folder support (community edition) is reported once by
   `place`; do not retry folder creation there. Tags-only placement on such an
   instance is a decision recorded as `N8N_PLACEMENT_FOLDERS=skip` in `.env`.

Check templates (`search_templates`) before building a workflow from scratch.
