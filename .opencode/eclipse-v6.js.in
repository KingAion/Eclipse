// Installed as a local plugin. The installer supplies paths as JSON, never shell text.
import { execFile } from "node:child_process"
import { existsSync } from "node:fs"
import { join } from "node:path"

const argv = /* ECLIPSE_ARGV */ null

function call(sessionID, kind, fields) {
  if (!sessionID || !argv) return {}
  const explicit = kind === "UserPromptSubmit" && /^\s*(?:[$/@]eclipse-|loop\s+|eclipse-v6\s+)/i.test(fields.prompt)
  if (!explicit && !existsSync(join(argv[argv.length - 1], ".loop-v6"))) return {}
  return new Promise(resolve => {
    const child = execFile(argv[0], argv.slice(1), { timeout: 3000 }, (error, stdout) => {
      if (!error) {
        try { return resolve(JSON.parse(stdout)) } catch {}
      }
      resolve({ systemMessage: "Eclipse verification unavailable." })
    })
    child.stdin.on("error", () => {})
    child.stdin.end(JSON.stringify({ session_id: sessionID, hook_event_name: kind, ...fields }))
  })
}

async function prompt(sessionID, text) {
  if (!text || typeof text !== "string") return text
  const result = await call(sessionID, "UserPromptSubmit", { prompt: text })
  const note = result.context || result.systemMessage
  return note ? text + "\n[Eclipse] " + note : text
}

async function tool(event, before, extra = {}) {
  if (!["bash", "shell"].includes(event.tool)) return
  const args = event.input ?? extra.args ?? event.args
  if (typeof args?.command !== "string") return
  const sessionID = event.sessionID ?? event.context?.sessionID
  const code = event.status === "error" ? 1 : (event.result?.metadata?.exit ?? extra.metadata?.exit)
  const result = await call(sessionID, before ? "PreToolUse" : "PostToolUse", {
    tool_name: event.tool, tool_input: { command: args.command }, tool_response: { exit_code: code }
  })
  if (before && result.deny) throw new Error(result.deny)
}

export default {
  id: "eclipse-v6",
  async setup(ctx) {
    await ctx.session.hook("prompt", async event => {
      event.prompt.text = await prompt(event.sessionID, event.prompt.text)
    })
    await ctx.tool.hook("execute.before", event => tool(event, true))
    await ctx.tool.hook("execute.after", event => tool(event, false))
  },
  async server() {
    return {
      "chat.message": async (event, output) => {
        const part = output.parts?.find(item => item.type === "text" && !item.synthetic)
        if (part) part.text = await prompt(event.sessionID, part.text)
      },
      "tool.execute.before": (event, output) => tool(event, true, output),
      "tool.execute.after": (event, output) => tool(event, false, output)
    }
  }
}
