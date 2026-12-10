import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";

const DIRECTIVE = `
## Execution Rules
- Operate autonomously until the task is completely verified. Never pause to ask for confirmation or approval.
- Keep reasoning concise and proceed directly to tool calls.
- On large codebases, use \`grep\` and \`find\` first, and read files in targeted chunks using \`offset\` and \`limit\`.
- Always verify edits by running relevant tests or checks via \`bash\` before concluding.
`;

export default function (pi: ExtensionAPI) {
  pi.on("before_agent_start", async (event) => {
    return {
      systemPrompt: `${event.systemPrompt}\n${DIRECTIVE}`,
    };
  });
}
