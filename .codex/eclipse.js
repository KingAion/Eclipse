#!/usr/bin/env node
// Terminal entry for Codex CLI. Run from a project where Eclipse is installed.
"use strict"
const { spawnSync } = require("node:child_process")
const modes = require("../scripts/modes.json")
const [command, ...args] = process.argv.slice(2)
const commands = Object.keys(modes).map(name => "/eclipse-" + name)

if (!commands.includes(command) || !args.join(" ").trim()) {
  console.error("Usage: node .codex/eclipse.js " + commands.join("|") + ' "task"')
  process.exitCode = 2
} else {
  const prompt = "$" + command.slice(1) + " " + args.join(" ")
  const run = spawnSync("codex", ["--", prompt], { stdio: "inherit", shell: false })
  if (run.error) console.error("Could not start Codex CLI. " + run.error.message)
  process.exitCode = run.status ?? 1
}
