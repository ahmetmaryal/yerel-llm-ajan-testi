import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { Type } from "@mariozechner/pi-ai";
import { defineTool, type ExtensionAPI } from "@mariozechner/pi-coding-agent";

const execFileAsync = promisify(execFile);

const mcpCallTool = defineTool({
  name: "mcp_call",
  label: "MCP Tool Call",
  description:
    "Call a tool on an HTTP/JSON-RPC MCP server. Defaults to http://127.0.0.1:8070/mcp (SearXNG search MCP). Pass tool_name='LIST_TOOLS' first if tool names are unknown.",
  parameters: Type.Object({
    tool_name: Type.String({ description: "MCP tool name to invoke (or 'LIST_TOOLS' to discover tools)" }),
    arguments_json: Type.Optional(Type.String({ description: "JSON object string of arguments (default: '{}')" })),
    server_url: Type.Optional(Type.String({ description: "MCP endpoint URL (default: http://127.0.0.1:8070/mcp)" })),
  }),
  async execute(_toolCallId, params) {
    const endpoint = params.server_url || process.env.MCP_URL || "http://127.0.0.1:8070/mcp";
    let parsedArgs: Record<string, unknown> = {};
    if (params.arguments_json) {
      try {
        parsedArgs = JSON.parse(params.arguments_json);
      } catch (e) {
        return {
          content: [{ type: "text", text: `Invalid arguments_json: ${String(e)}` }],
          isError: true,
          details: {},
        };
      }
    }

    const isList = params.tool_name === "LIST_TOOLS" || params.tool_name === "tools/list";
    const payload = isList
      ? { jsonrpc: "2.0", id: Date.now(), method: "tools/list", params: {} }
      : { jsonrpc: "2.0", id: Date.now(), method: "tools/call", params: { name: params.tool_name, arguments: parsedArgs } };

    try {
      const resp = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Accept": "application/json, text/event-stream",
        },
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(20000),
      });
      const text = await resp.text();
      if (!resp.ok) {
        return {
          content: [{ type: "text", text: `MCP HTTP ${resp.status}: ${text.slice(0, 1500)}` }],
          isError: true,
          details: {},
        };
      }
      return {
        content: [{ type: "text", text }],
        details: { endpoint, tool: params.tool_name },
      };
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      return {
        content: [{ type: "text", text: `MCP call failed (${endpoint}): ${msg}` }],
        isError: true,
        details: {},
      };
    }
  },
});

const reaTool = defineTool({
  name: "rea",
  label: "Rea Reverse Engineering CLI",
  description:
    "Run `rea` reverse-engineering commands with strict token budgeting. " +
    "Key commands: `analyze <path>`, `inspect <path>`, `inspect-artifact <path>`, `list-procedures <path>`, " +
    "`decompile <path> <addr_or_--procedure>`, `xrefs <path> <addr>`, `search <path> <pattern>`, " +
    "`inspect-binary-hardening <path>`, `inspect-elf-dependencies <path>`, `inspect-go-binary <path>`, " +
    "`inspect-rust-binary <path>`, `inspect-model-artifact <path>`, `inspect-sqlite-database <path>`, `guidance <topic>`. " +
    "Pass `['<cmd>', '--schema']` to check exact arguments. Use `filter_output` and `token_limit`/`token_offset` to avoid context overflow.",
  parameters: Type.Object({
    args: Type.Array(Type.String(), { description: "Subcommand and arguments for rea (e.g. ['analyze', './bin'])" }),
    token_limit: Type.Optional(Type.Number({ description: "Max output tokens (default: 1500, max: 3000)" })),
    token_offset: Type.Optional(Type.Number({ description: "Skip first N tokens for pagination (default: 0)" })),
    filter_output: Type.Optional(Type.String({ description: "Key path filter, e.g. 'procedures[0,10],normalized_result.items'" })),
    format: Type.Optional(Type.String({ description: "Output format: toon | json | yaml | md | jsonl | csv (default: toon)" })),
  }),
  async execute(_toolCallId, params) {
    const isMetaFlag = params.args.includes("--schema") || params.args.includes("--help");
    const limit = Math.min(Math.max(params.token_limit ?? 1500, 100), 3000);
    const cliArgs = [...params.args];

    if (!isMetaFlag) {
      cliArgs.push("--token-limit", String(limit));
      if (params.token_offset && params.token_offset > 0) {
        cliArgs.push("--token-offset", String(params.token_offset));
      }
      if (params.filter_output) {
        cliArgs.push("--filter-output", params.filter_output);
      }
      cliArgs.push("--format", params.format || "toon");
    }

    try {
      const { stdout, stderr } = await execFileAsync("rea", cliArgs, {
        timeout: 30000,
        maxBuffer: 1024 * 1024 * 4,
      });
      const out = stdout.trim() || stderr.trim() || "(empty output)";
      return {
        content: [{ type: "text", text: out }],
        details: { args: cliArgs },
      };
    } catch (err: unknown) {
      const e = err as { stdout?: string; stderr?: string; message?: string };
      const detail = (e.stderr || e.stdout || e.message || String(err)).slice(0, 2000);
      return {
        content: [{ type: "text", text: `rea failed: ${detail}` }],
        isError: true,
        details: { args: cliArgs },
      };
    }
  },
});

export default function (pi: ExtensionAPI) {
  pi.registerTool(mcpCallTool);
  pi.registerTool(reaTool);
}
