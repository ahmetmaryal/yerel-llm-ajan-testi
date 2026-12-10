import { writeFileSync } from "node:fs";
import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";

const MAX_CHARS = 5000;

export default function (pi: ExtensionAPI) {
  pi.on("tool_result", async (event) => {
    const blocks = event.content ?? [];
    let totalLen = 0;
    for (const b of blocks) {
      if (b.type === "text" && typeof b.text === "string") {
        totalLen += b.text.length;
      }
    }

    if (totalLen <= MAX_CHARS) {
      return;
    }

    const fullText = blocks
      .filter((b): b is { type: "text"; text: string } => b.type === "text")
      .map((b) => b.text)
      .join("\n");

    const dumpPath = `/tmp/pi_overflow_${event.toolName}_${Date.now()}.txt`;
    try {
      writeFileSync(dumpPath, fullText, "utf-8");
    } catch {
      // Yazma basarisiz olursa kirpilmis metni don
    }

    const head = fullText.slice(0, MAX_CHARS);
    const notice =
      `\n\n[OUTPUT TRUNCATED: ${totalLen} chars exceeded ${MAX_CHARS} limit. ` +
      `Full output saved to ${dumpPath}. Use read(offset, limit) or grep to inspect specific lines.]`;

    return {
      content: [{ type: "text", text: `${head}${notice}` }],
    };
  });
}
