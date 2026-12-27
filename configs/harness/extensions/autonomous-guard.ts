import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";

const DIRECTIVE = `
## Execution Rules
- Operate autonomously until the task is completely verified. Never pause to ask for confirmation or approval.
- Keep reasoning concise and proceed directly to tool calls.
- On large codebases, use \`grep\` and \`find\` first, and read files in targeted chunks using \`offset\` and \`limit\`.
- Always verify edits by running relevant tests or checks via \`bash\` before concluding.
`;

const MAX_LENGTH_RETRIES = 2;

export default function (pi: ExtensionAPI) {
  let lastStopReason: string | undefined;
  let lengthRetries = 0;

  pi.on("before_agent_start", async (event) => {
    return {
      systemPrompt: `${event.systemPrompt}\n${DIRECTIVE}`,
    };
  });

  pi.on("message_end", async (event) => {
    const msg = event.message as { role?: string; stopReason?: string } | undefined;
    if (msg?.role === "assistant") {
      lastStopReason = msg.stopReason;
      if (lastStopReason !== "length") {
        lengthRetries = 0;
      }
    }
  });

  pi.on("agent_settled", async () => {
    if (lastStopReason !== "length") {
      return;
    }
    lengthRetries += 1;
    lastStopReason = undefined;
    pi.sendUserMessage(
      "Your previous output hit the token limit and was truncated. Continue from where you left off, keep reasoning concise, and finish executing the required tool calls and writing the output files.",
    );
  });
}

