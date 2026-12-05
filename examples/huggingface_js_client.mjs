// Minimal HuggingFace.js (@huggingface/mcp-client) example for Marketplace Hub MCP (Gradio SSE).
// Prerequisites: npm install @huggingface/mcp-client
// Usage: HF_TOKEN=hf_... node examples/huggingface_js_client.mjs

import { Agent } from "@huggingface/mcp-client";

const mcpUrl = process.env.MCP_URL || "http://127.0.0.1:7860/gradio_api/mcp/sse";
const hfToken = process.env.HF_TOKEN;

if (!hfToken) {
  console.error("Set HF_TOKEN in your environment before running this example.");
  process.exit(1);
}

const agent = new Agent({
  provider: "hf-inference",
  model: process.env.HF_MODEL || "Qwen/Qwen2.5-72B-Instruct",
  apiKey: hfToken,
  servers: [
    {
      type: "sse",
      url: mcpUrl,
    },
  ],
});

await agent.loadTools();

const prompt =
  process.argv.slice(2).join(" ") ||
  "List available marketplaces and get the sales summary for 2026-01-01 to 2026-01-31.";

for await (const chunk of agent.run(prompt)) {
  if (chunk.choices?.[0]?.delta?.content) {
    process.stdout.write(chunk.choices[0].delta.content);
  }
}
process.stdout.write("\n");
