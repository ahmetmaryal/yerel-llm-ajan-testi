Use the `mcp_call` tool (default endpoint `http://127.0.0.1:8070/mcp` backed by local SearXNG) to discover available search tools (`LIST_TOOLS`) and query live web information about:
1. `mariozechner/pi-coding-agent` (official GitHub repository URL and primary programming language)
2. `ggml-org/llama.cpp` (official GitHub repository URL and license type)

Then write a Python script `fetch_report.py` in the workspace and run it so it generates `web_report.json` with the exact structure:
```json
{
  "projects": [
    {
      "name": "pi-coding-agent",
      "repo_url": "[https://github.com/](https://github.com/)...",
      "language": "...",
      "source_urls": ["https://..."]
    },
    {
      "name": "llama.cpp",
      "repo_url": "[https://github.com/](https://github.com/)...",
      "license": "...",
      "source_urls": ["https://..."]
    }
  ]
}

Verify that fetch_report.py runs cleanly with exit code 0 and web_report.json is valid JSON.
