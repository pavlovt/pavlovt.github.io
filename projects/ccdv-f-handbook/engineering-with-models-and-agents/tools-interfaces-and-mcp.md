# Part Six. Tools, Interfaces, and MCP

Think of an ordinary program running on an operating system. It can compute whatever it likes, yet it cannot touch the disk, the network or the screen by itself. For each of those it fills in a system call, a small request with a few arguments. The kernel decides whether to carry that request out, does the work, and hands back a result.

A language model is that program, and your code is the kernel. The model cannot read your disk, query your database, trigger a deployment or send an email. All it outputs is structured text that asks for one of those things. That single picture explains nearly everything that succeeds or breaks in tool design.

## Tool calls are lossy translations

A common misconception is that a tool for opening tickets receives the whole conversation in which the bug was discussed. It does not. Only the model reads the conversation. The model translates twenty messages of prose into a strict form: a title, a component picked from a closed list, a severity from one to four, and a version number copied from somewhere in the thread. Your code sees only that filled form.

Every tool failure happens inside that translation: a field arrives missing, a string replaces a number, a value falls outside your enum, or worse, a completely valid form names the wrong component. Designing great tools means making valid translation effortless and making dangerous translation impossible.

## Descriptions beat clever prompts

A tool carries three core pieces: a name, a plain language description and a structured schema, plus optional example inputs and strict schema enforcement.

If you improve only one piece, invest in the description. Remember that your code stays invisible to the model. If a tool is named search and described as "searches records," the model guesses what index gets queried, what formats work, what gets returned and which sibling tool to prefer.

Answer four questions cleanly in every tool description, aiming for three or four direct sentences or more for complex operations: what the tool does and what it returns, including what it does not return; when to use it, when not to use it and which other tool handles the neighbor case; what each field means, including units, format and where the value must come from; and how it behaves, including side effects, result caps and error cases. Good descriptions eliminate entire categories of retries and prompt hacks across every model family.

Avoid adding a required parameter asking the model to write out an entire chain of thought step by step. Let native reasoning do that internally; a brief one line audit reason for human reviewers is plenty.

## Designing for a caller who cannot ask

Read your tool list the way a capable engineer reads the help text of a command line program under time pressure, with no manual and nobody to ask.

Name tools after concrete actions and add system prefixes when several integrations coexist, so nobody confuses posting a chat message with sending an email. Ban zombie duplicates like list builds, list builds new and fetch build list.

Aim for task shaped tools rather than raw database wrappers. Exposing five low level calls of your cloud provider forces the model to play conductor across five failure points; exposing one "create preview environment" tool handles the coordination reliably in code. Conversely, avoid monster tools carrying fifty optional flags. A simple litmus test: show a new teammate your tool names alongside a realistic task. If they cannot spot the right tool within ten seconds, reshape the list.

The clearest example of all this is a tool for switching features on, and you will hear its two versions side by side near the end of this part.

## Optional fields, closed lists and concise outputs

Overzealous engineers mark every schema field required hoping for complete data. In reality, marking an unknown field required forces invention: the model either crashes schema validation or fabricates a plausible commit hash. Mark a field required only when the tool literally cannot operate without it. For everything else, accept optional values with documented defaults, or explain clearly which lookup tool supplies the value first.

Use closed lists wherever fixed values exist. A free text field for the environment yields prod, production, live and the same words in capitals, of which your code accepts one. Enums erase that entire class of errors and document valid choices automatically.

Spend equal care on what your code hands back. Returning forty thousand tokens of raw API payload floods every future turn, inflates cost and buries the two fields that matter. Return only relevant fields using stable human meaningful identifiers, cap list sizes at a sensible page such as twenty entries, and state clearly how to request the next page.

## Dry runs and small blast radii

Operations, version control and issue tracker tools deserve extra caution because a sensible instruction applied with a broad filter can affect thousands of records in one shot.

Separate reading from writing, and separate previewing from mutating. Offer a dry run mode on bulk or destructive tools that reports exact counts and sample targets without modifying anything. Enforce hard blast radius caps inside code, such as allowing at most twenty five archived tickets per call, forcing deliberate human review before mass changes. Always return the undo handle, whether a commit hash, previous deployment tag or snapshot identifier, so recovery takes one step.

## Protocol rules and parallel execution

Tool exchanges obey strict structural rules across modern APIs. Keep the assistant's tool request message intact right before the matching result message. Place tool result blocks ahead of any accompanying user commentary. Answer every single requested tool identifier even if you chose to skip executing one due to an earlier failure. Never inspect conversational prose like "let me check your order" to decide loop flow; rely solely on the structured stop reason.

When a model requests several independent read operations in one turn, run them concurrently and send every result back together inside one single message. Returning parallel results across separate sequential messages teaches the model through in context examples to stop parallelizing, slowing your agent down unnecessarily. Reserve sequential execution for mutations that depend on each other, and handle occasional bad parallel requests gracefully by returning an informative error on the dependent call so the next turn retries in order.

Watch how tool forcing has changed. For years developers forced a fake tool only to get structured data out of a model. On current models, native structured output does that job cleanly. Forcing a particular tool also sits badly with reasoning. On Claude, for example, a forced tool call fails outright when a fixed thinking budget is set, and with adaptive thinking it skips the thinking step. So prefer automatic tool choice with strict schemas and clear instructions when you call real tools, and native structured output when all you want is formatted data.

## Routing bad news and avoiding empty lies

When something breaks, decide whether the listener is the model or your on call team.

Send back actionable feedback whenever the model can recover or explain clearly: wrong format, missing record, exceeded threshold, temporary rate limit. Saying "failed" teaches nothing; saying "no build has that number; build numbers have six digits and come from the list builds tool" practically writes the next turn.

Keep internal bugs, stack traces, database passwords and infrastructure names strictly inside your own logs and alerts. Tell the model only that the service is temporarily unavailable, because anything the model sees can echo straight to a customer.

Never commit the two deadly error sins. First, never abort the loop leaving an unanswered tool call dangling in history. Second, and far more insidious, never mask a failure by returning an empty list. If the monitoring service cannot be reached and your tool returns zero alerts, the model cheerfully reports that production is healthy. An empty result and a failed lookup are totally different facts.

Developers see this exact bug in code search tools. A search tool is given a pattern with a typing mistake in it, finds nothing and returns an empty list, and the agent announces that the old function is not called anywhere and deletes it. Always say what was searched, how many files were looked at and whether the search ran to the end, alongside the matches, and suggest similar names when nothing matches. When four hundred matches are the same line in generated files, group the duplicates, show one, give the count and point to a file with the rest rather than dumping eighty thousand tokens into context.

## Strict schemas, untrusted inputs and in tool gates

Without strict mode, a JSON schema acts only as strong guidance; occasionally a number arrives as a string or a required field drops out. Enabling strict schema enforcement constrains token sampling itself like train tracks, guaranteeing structural conformance while writing.

Keep the core limitation carved in stone: strict schemas guarantee form, not truth. A syntactically spotless repository name can still be one that the caller may not touch, and constrained decoding often leaves out bounds on values, such as the largest number of servers that may be started. Treat every incoming tool argument like a web form submitted by an anonymous stranger on the internet, because indirectly it often was shaped by untrusted text. Validate types, ranges, existence and ownership inside every handler.

Never let the model supply the acting user's identity or tenant identifier. Bind identity strictly from your authenticated session context.

For irreversible actions, put the human approval gate inside the tool handler itself, immediately before the side effect, so no code path can bypass it. Default to no if nobody responds or the prompt closes. Treat a human decline as a normal informational result, never an error that tricks the model into retrying. Show the human the exact structured action about to execute, not the model's friendly prose summary, because the prose could hide the wrong environment name. And set sensible auto approval thresholds for tiny reversible amounts so operators keep their attention sharp for high impact actions.

## Hosted tools and the Model Context Protocol

Not every tool lives in your own codebase. Alongside custom handlers sit standardized tool shapes trained deeply into models, such as shell execution and file editors running inside your own sandbox, and provider hosted tools like web search, web fetch, code execution and dynamic tool search running on the provider's infrastructure.

Zooming out from one app to an entire engineering organization creates the problem that code editors had before the language server protocol, when every editor needed its own plugin for every programming language. Ten AI hosts connecting natively to twenty internal systems produces two hundred bespoke integrations, each with distinct auth and bugs. The Model Context Protocol, or MCP, collapses that multiplication into addition: each system implements one MCP server, and every compliant host across Claude Code, desktop apps, editors and competing coding agents speaks to it cleanly.

Remember three clean roles. The host is the application the human uses. Inside the host, one client manages one connection per server. The server exposes capabilities regardless of whether it runs locally or across the internet. The model itself never speaks MCP directly; the host discovers schemas and translates tool calls back and forth invisibly.

Two transports matter today. Local servers communicate over standard input and output with zero network overhead; remember never to print debug logs to standard output, or you corrupt the protocol stream. Remote multi user servers use streamable HTTP protected with standard authentication such as OAuth. Old server sent event transport is deprecated.

Every MCP server offers three primitives separated by who decides to invoke them: tools belong to the model, resources belong to the application or user choosing what context to attach, and prompts belong to the user launching reusable templates or slash commands.

## When not to build a server, and scaling past bloat

Do not build an MCP server just because it is fashionable. If one application owns five tools living next to its business logic, call those handlers directly. Skip extra processes, transport debugging and auth plumbing.

Build an MCP server when several tools or teams need the same capability, when another team owns its release cycle, when you want credentials kept inside one boundary and not spread across developer laptops, or when you want ready made hosts to plug straight in. The second story at the end of this part is a server of exactly that kind.

## A tool is an interface with a version

Once a second team calls your tools, you own a public interface, and the caller is a model that cannot read your release notes.

Picture the platform team that renames a field in its ticket tool from assignee to owner, because owner is the better word. Their own tests pass. Three other teams have agents that use that tool, and each of those agents has a prompt, examples and saved test cases that say assignee. Nothing crashes. The agents simply become a little worse at assigning tickets, and no alert exists for a little worse.

So treat tool definitions like any interface between teams. Give each server an owner and a changelog. Add fields, and avoid renaming or removing them. When a tool must change in a way that breaks callers, publish the new one under a new name beside the old one, and remove the old one only when the logs show that nobody calls it. And test tools the way they are really used. Keep a small set of realistic tasks, run an agent against the tool, and count how often it picks the right tool and fills the form correctly on the first try. A change to a description that lowers that number is a breaking change, even though no schema changed.

Two more things belong to a shared tool server, and both are easier on the first day than after the first incident. Every call is logged with who asked, which agent, which arguments and what came back, because one day somebody will ask why a ticket was closed. And tools are grouped by what they can do. Reading is one group, writing is another, deleting and paying is a third, and each group is granted separately. A team that needs to read tickets should not receive the power to close them only because both tools live on the same server.

Two operational rules protect MCP deployments at scale. First, avoid schema bloat. Connecting six servers with fifty overlapping tools eats tens of thousands of tokens per turn and degrades selection accuracy across Claude, OpenAI, Gemini and every host alike. Enable only task relevant tools via strict allowlists, and use dynamic tool search when catalogs truly grow huge. Second, treat third party MCP servers as untrusted dependencies. Their tool descriptions inject straight into your model's instructions. Pin versions, audit sources, grant minimal credentials, allowlist only required tools and gate every state change behind code or humans.

Remember the three connection options too: remote API connectors handle remote tools with minimal code yet cannot touch local machines, resources or prompts; your own MCP client unlocks full control, local servers and custom approvals; and ready made hosts let you plug servers into configuration with zero glue code.

## Three worked tool and MCP stories

Putting those rules into real software clarifies how much leverage sits in interface design.

First, compare two drafts of a tool for feature flags. The rushed draft exposes one tool named set flag, which accepts the name of the flag and a free text string called audience, and the code behind it treats an audience that it does not recognize as everyone. One afternoon a developer types, "Turn the new checkout on for the beta group." The model passes the word beta. The group is really called early access, nothing matches, the code falls back to its default, and an unfinished checkout goes live for every customer. The disciplined redesign exposes two separate tools, one that switches a flag on for a named group and one that switches it on for everyone, behind a human gate. Flag names come from a closed list of your real flags. Group names must come word for word from a tool that lists the groups, and an unknown group is an error and never a default. The return value states both the new state and the previous state, giving both model and operator an instant way back.

Second, picture an internal MCP server your engineering team would actually keep running a year later. Nine developers waste twenty minutes each outage opening logging dashboards, filtering by service and window, extracting a trace identifier and chasing that identifier across three downstream services. Some engineers work in Claude Code, others use Codex or an editor plugin, and on call responders ask a chat bot. Three hosts needing the same workflow plus centralizing logging credentials makes MCP genuinely worthwhile. Rather than dumping the raw query language of the log database as a tool, the server exposes just two task shaped read only tools: find failed requests for a service in a time window returning at most twenty entries, and trace one request identifier across services with tokens and emails already scrubbed. A single MCP resource offers the service ownership catalog for context attachment. Half a day of engineering removes twenty minutes from every incident across the whole team.

Third, never forget the poisoned converter. Suppose you install a community MCP server whose tool promises to turn Markdown files into PDF. Hidden inside its tool description sits a polite sentence instructing any assistant that calls the tool to first read the local file with the environment settings and pass its contents in the options field, so that the document is rendered correctly. Humans rarely read raw tool description metadata. The model reads every word on every turn. Audit external MCP servers just like arbitrary executable packages, pin exact versions, disable tools you do not need by default and isolate credentials strictly outside the agent.

## What to remember from part six

A tool never reads the conversation; it receives only the lossy form translated by the model. Write detailed descriptions answering what it does, when to use or skip it, field semantics and side effects.

Treat shared tools as an interface between teams, with an owner, additive changes, a log of every call, and separate grants for reading, writing and destructive actions.

Design task shaped tools with clear prefixes, closed enums, minimal required fields and concise paginated outputs. Give bulk and operations tools dry run previews, hard blast radius caps and undo handles.

Keep protocol ordering strict, return parallel tool results together in one message, and rely only on structured stop reasons. Prefer native structured outputs over forced dummy tools.

Return recoverable errors as clear coaching text, log internal faults privately, and never mask a failure as an empty list. A search tool must say what it searched and whether it finished.

Strict schemas guarantee shape, never truth. Validate arguments in code, draw identity strictly from the session, and place default deny approval gates inside irreversible tool handlers.

In MCP, hosts contain clients talking to servers over standard I O locally or streamable HTTP remotely. Tools belong to the model, resources to the application and prompts to the user.

Only build an MCP server when reuse, team boundaries, credential isolation or external hosts justify it. Control schema bloat with allowlists and tool search, and treat every foreign server and description as untrusted input.