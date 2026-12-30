// Load the generated plugin and exercise both host callback shapes without a model.
import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import { readFileSync } from "node:fs"
const [file, python, controller] = process.argv.slice(2)
const source = readFileSync(file, "utf8")
const { default: plugin } = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"))
assert.equal(plugin.id, "eclipse-v6")
for (const generation of ["v1", "v2"]) {
  const sessionID = "test-" + generation
  let prompt = "/eclipse-light Check once."
  const cmd = "echo sample"
  let send, before, after
  if (generation === "v2") {
    const hooks = {}
    const domain = { hook: async (name, fn) => { hooks[name] = fn } }
    await plugin.setup({ session: domain, tool: domain })
    send = async () => {
      const event = { sessionID, prompt: {text: prompt} }
      await hooks.prompt(event)
      return event.prompt.text
    }
    const event = { tool: "bash", sessionID, input: {command: cmd} }
    before = () => hooks["execute.before"](event)
    after = () => hooks["execute.after"]({...event, status: "completed", result: {metadata: {exit: 0}}})
  } else {
    const hooks = await plugin.server()
    send = async () => {
      const output = {parts: [{type: "text", text: prompt}]}
      await hooks["chat.message"]({sessionID}, output)
      return output.parts[0].text
    }
    const event = { tool: "bash", sessionID }
    before = () => hooks["tool.execute.before"](event, {args: { command: cmd }})
    after = () => hooks["tool.execute.after"]({...event, args: {command: cmd}}, {metadata: {exit: 0}})
  }
  assert.match(await send(), /Eclipse Light/)
  prompt = generation === "v2" ? "/eclipse-full Check exception." : "@eclipse-v6 Loop Full. Check exception."
  const note = await send()
  assert.match(note, /recheck affected/)
  const key = note.match(/--session (opencode-[0-9a-f]+)/)[1]
  function ctl(...args) {
    execFileSync(python, ["-I", "-B", controller, "--session", key, ...args])
  }
  ctl("begin", "go")
  ctl("fact", "go", "fail", "pending")
  ctl("guard", "go", cmd, "--once")
  await assert.rejects(before, /prerequisite go is fail/)
  ctl("fact", "go", "pass", "confirmed")
  await before()
  await after()
  await assert.rejects(before, /attempt already reserved/)
  const state = JSON.parse(readFileSync(".loop-v6/" + key + ".json", "utf8"))
  assert.equal(Object.values(state.calls)[0].exit, 0)
}
