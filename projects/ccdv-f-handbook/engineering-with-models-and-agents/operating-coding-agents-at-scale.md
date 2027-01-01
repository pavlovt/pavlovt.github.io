# Part Seven. Operating Coding Agents Across a Team

Up to here, much of our attention went into building systems around a model API. Now we look at a different engineering task: operating finished coding agents across a real software team.

Think of what happens when a new service joins your production cluster. Nobody teaches it how to compute. You give it three things. A configuration file tells it what it needs to know about its surroundings. An access policy decides what it can reach, and the platform enforces that policy whatever the service's own code intends. And health checks run on a schedule, whether anybody remembers them or not. Notice the crucial distinction between the first two: a line in the configuration is a note that the service may or may not act on; the access policy is a lock.

Every modern coding agent, whether Claude Code, OpenAI Codex, Cursor, Gemini CLI or another harness, gives you the same three things: notes that it reads, locks that it cannot open, and checks that run by themselves. Mastering which mechanism fits which rule turns an unpredictable novelty into dependable team infrastructure.

## APIs, chat tools and coding agents

Keep three categories clean. A model API is for building your own software: you own the loop, tools, permissions and state. A chat interface is for quick conversations, brainstorming and pasted snippets. A coding agent is a complete autonomous harness wired directly into your repository, shell, tests and external tools. You do not build its loop; you configure its boundaries, instructions and automation.

Most serious coding agents run inside the terminal, inside editors, inside desktop apps and headlessly inside continuous integration pipelines using the exact same repository configuration. Set the repository up once and every surface benefits.

## Short, non obvious, portable instruction files

Every fresh agent session wakes up with zero memory of yesterday. Repository instruction files supply the morning briefing: in Claude Code that is the Claude M D file; across Codex, Cursor, Gemini CLI and many other tools, teams converge on a shared agents instruction file at the repository root.

Two discipline rules keep these files effective instead of toxic. First, include only facts an agent needs on nearly every session and cannot cheaply discover by reading code: the one script that starts the local services in the right order, the warning that the integration tests take twenty minutes, the folder of code copied from other teams that is never edited here, the rule that money is stored as whole cents, and which of the two API versions still receives new endpoints. Strip away fluff like "we follow best practices" or "this service is written in Go." Every wasted line steals attention from the lines that prevent real mistakes. Keep each root file lean, ideally well under two hundred lines, moving corner specific rules into scoped subfolder files.

Second, avoid instruction drift across mixed tool teams. When half the engineers use Claude Code and half use Codex or Cursor, maintaining three diverging rulebooks guarantees contradictions within two months. Store your shared architecture facts, build commands and team rules in one tool neutral file at the root, and keep any tool specific wrapper tiny and pointing straight to that single source of truth.

Remember hierarchy too. Many tools layer organization rules, personal global habits, shared team files in git and private local overrides together rather than replacing one with another. Treat the instruction file the way you treat alert rules: add a line when an agent has made the same mistake twice, and delete the lines that no longer catch anything.

## Guidance, permissions and deterministic hooks

Here lies the single most important operational rule for coding agents. Never confuse a sentence inside an instruction file with an enforced control.

Using Claude Code's crisp architecture as our concrete model, three distinct mechanisms divide the job cleanly.

Instructions are guidance. They belong to matters of taste and judgment that a script cannot verify: "write error messages that tell the user what to do next," "prefer small cohesive functions," "check whether an existing helper covers this first."

Permissions are locks enforced by the harness program itself, not the model. Rules divide into deny, ask and allow, typically evaluated strictly in that order: deny first, then ask, then allow. That means a permissive allow rule cannot punch a hole through a broader deny rule; if you need an exception, narrow the denial. Put secret folders, production credentials and forbidden network hosts into deny rules. Remember too that text matching rules over shell commands act as speed bumps rather than airtight sandboxes, because shell commands can be phrased creatively. For hard isolation, pair permission rules with containers or the sandbox of the operating system.

Hooks are deterministic scripts triggered automatically by lifecycle events, such as before a tool runs, after a file edits or when the agent tries to finish. Because ordinary code runs the hook outside the model conversation, it costs zero prompt tokens and never forgets on turn forty. In Claude Code's model, a pre tool hook returning exit code zero permits the action, returning exit code two blocks it and hands your error message straight back to the model so that it corrects course. Exit code one, the ordinary code for a failure, only logs a hook error, and the action goes ahead. Watch that pitfall whenever you author hooks in any harness: always verify with a real failing test that your blocking hook genuinely blocks.

Three developer hooks pay for themselves on day one across almost any team. First, protect generated files from edits, blocking with the message "this file is generated from the schema; change the schema and run the generator." Second, auto format edited files right after edits so code reviews show pure logic. Third, run your type checker and fast test subset when the agent claims it is finished, turning "done" from an opinion into a gate. Keep stop hooks fast; a ten minute gate gets disabled by Thursday. And mirror critical hooks inside server side continuous integration, because local edit hooks can be bypassed by shell commands or disabled flags.

## Permission modes and safe automation defaults

Harnesses offer modes balancing friction against safety. Interactive exploration belongs in read only plan mode, letting the agent read, search and propose changes before touching a single line. Active implementation fits accept edits mode while you watch diffs roll past. Routine manual mode prompts before unfamiliar commands. Unattended continuous integration demands a strict deny by default mode, often called "don't ask," where anything not explicitly pre allowed fails immediately rather than hanging or guessing. Bypass modes stripping every safeguard belong strictly inside disposable isolated containers with zero real secrets.

Watch for a smart supply chain safeguard in mature tools: a committed repository configuration file should never silently switch you into automatic or bypass permission mode simply because you cloned an unknown repository. High autonomy modes must come from you or your organization's managed policy.

## Skills, specialized subagents and multi agent scaling

Long, infrequent checklists such as cutting a release or migrating a schema do not belong inside the always loaded root instruction file. Turn them into reusable skills, sometimes historically called custom commands. On startup the harness loads only short names and descriptions; the full playbook loads strictly when invoked by a user typing a slash command or selected automatically for a matching task. For risky skills such as deploying or publishing, disable automatic model invocation so only a human triggers them explicitly.

Define a small bench of focused subagents with narrow tool lists. A test triage subagent that runs failing suites, reads two thousand lines of noise and returns a ten line root cause summary keeps your main context window spotless. A read only code reviewer subagent lacking edit permissions physically cannot sabotage code while reviewing it.

Scale thoughtfully from one session to many. Turn up reasoning effort when one agent needs deeper analysis on a tangled problem. Reach for orchestrated multi agent workflows, such as Claude Code's Ultracode mode or parallel background task harnesses in other ecosystems, only when work genuinely spans dozens or hundreds of independent files or audit checks. Notice that orchestrated modes often lift guardrails like parallel subagent caps and cost warnings to move quickly, so switch them on deliberately for big jobs and switch them straight back off afterwards.

## What the organization decides

Picture a new colleague in their second week. They find a community MCP server that promises to manage cloud resources, install it, and give it their own cloud token, which happens to have administrator rights. Nothing bad happens. But nobody chose that risk. It was taken by the newest person in the team, on a Tuesday, because a blog post recommended it.

Settings come in layers, and a team lead should know which decision belongs to which layer. A developer's own settings are for taste, such as the editor, the favorite model and personal shortcuts. The repository's shared settings are for facts about this code base, such as the test command, the protected folders and the hooks. And above both sits the layer that most teams forget, the policy that the organization manages, which neither a developer nor a repository can loosen.

Four decisions belong in that top layer. Which coding tools and which model providers are approved for company code at all. Which permission modes are switched off for everybody, with the mode that skips all checks first on the list. Which MCP servers may be connected, as a list of allowed ones and not a list of forbidden ones. And where the tools may send data, which for regulated code may mean one provider, one region and no retention.

Keep that policy short, and say the reason beside each rule. A rule that nobody understands is worked around within a month. A rule that says "no unapproved servers, because their descriptions are read by the model as instructions" is one that people repeat to each other.

## Work that you did not watch

More and more coding agents run in the background. You describe a task, close the laptop, and an hour later a pull request is waiting. That changes what you have to be good at. At your desk you steer with small corrections. In the background nobody steers, so everything depends on the brief at the start and the evidence at the end.

A developer writes, "Fix the flaky tests in the billing module," starts five such tasks before lunch, and comes back to five pull requests. Two are fine. One fixed the flakiness by adding a wait of two seconds. One touched forty files. One reports success, and it ran the tests in a container where the database was never started. Sorting that out takes longer than the tasks would have taken by hand.

Three habits make background work pay. First, write the brief as you would for an engineer in another time zone, who will read it while you sleep. The goal, the boundary, what finished means, and what to do when stuck, which is to stop and report, not to improvise. Second, ask for the evidence in the pull request itself. Which commands ran, what they printed, how many tests ran and how many were skipped, and what was not checked. Third, limit how much you start. The number of agent tasks you launch in a day should be the number of pull requests you can review properly that day, and for most people that is three or four, not fifteen. Unreviewed pull requests are stock on a shelf. They go stale, they conflict with each other, and each one is a small piece of work that somebody has to take up again.

## MCP scopes and agents in the build pipeline

When wiring external MCP servers into a team repository, keep scope clear: local settings stay private to one developer on one repository, user settings follow one developer across every repository, and project settings live in version control for the whole team. Never commit raw tokens inside shared server configs; reference environment variable names so every teammate supplies their own credentials. Mature harnesses prompt teammates for explicit consent before launching a server declared in a freshly cloned repository, for the exact same reason they block auto bypass modes.

Finally, push coding agents into headless continuous integration where nobody waits at a terminal. Triaging failing pull requests, bisecting flaky tests across commits, proposing routine dependency bumps and drafting release summaries all shine unattended. Run them in deny by default mode with narrow read and comment tool allowlists, hard turn and spend caps, and zero production secrets. Remember that pull requests opened by external contributors carry untrusted prose, so never let an unattended agent holding write tokens or cloud keys process arbitrary outsider input.

## A good feature day and an incident day

On a healthy feature day, adding a second currency to an invoicing service that was built for one, you start by trimming your instruction file down to real non obvious rules and allowing fast tests. You open in plan mode, letting a read only explorer discover that the monthly report quietly adds up amounts without looking at their currency. You adjust the plan in minute ten instead of week three, switch to edit mode, write a failing acceptance test first so that the goal is fixed, commit small verified slices, compact when context grows long, and clear the session cleanly before starting an unrelated task. Over time, repeated explanations graduate into skills and repeated formatting slips graduate into hooks.

On a bad afternoon, when some invoices come out with a total of zero right after a deploy, you do not type "fix it fast" at an agent. First you press your deterministic rollback button so customers recover immediately. Then you open plan mode against the diff between the good and the bad release, listing the top hypotheses with concrete lines and tests. Once you pinpoint a lookup which assumes that an exchange rate exists for every date, you write a test with an invoice dated on a Sunday, when no rate is published, confirm that it fails on the bad commit and passes on the old one, ship the small fix, hunt for other places sharing the same hidden assumption, add one crisp line to the root instruction file, and draft the postmortem while the facts remain fresh.

## Two repository instruction files side by side

Listen to the difference between noise and signal inside a shared instruction file.

The weak file reads: "This service is written in Go and offers a REST interface. We follow best practices and keep functions small. Handlers live in the handlers package. Please make sure that every change is well tested." Every line is accurate, and zero lines change behavior. Any coding agent discovers the language and the layout within two seconds, and nobody sets out to write sloppy code on purpose.

The strong file reads: "Start the local services with the start script and nothing else; in any other order the tests fail with a connection error that explains nothing. The integration tests take twenty minutes, so run only the package you changed and leave the full run to the pipeline. Everything in the vendor folder is copied from other teams; never edit it here. An amount is a whole number of cents with its currency beside it, never a floating point number. Version one of the API is frozen for two large customers; new endpoints go into version two only." Every single line prevents a real expensive mistake a teammate actually made. Apply that filter ruthlessly during review: which specific mistake happens if we delete this line? If nobody can name one, delete it.

## A pipeline agent built safely

Now trace one unattended continuous integration workflow that pays for itself every week without creating a security hole.

When a test flakes across recent commits on the main branch, a scheduled job starts a coding agent inside an isolated container with zero cloud keys and zero push privileges to main. It runs strictly in deny by default permission mode with a minimal allowlist: read repository files, search git history, run the single flaky test repeatedly, and post one comment on the tracking issue summarizing reproduction rate, offending commit range and suspected root cause. Turn count is capped at twenty; spend is capped at a couple of dollars; wall clock stops after five minutes. Notice what it cannot do: edit production code, disable the test, touch secrets or merge anything.

Compare that with pointing an unrestricted agent carrying deployment tokens at arbitrary pull requests from public forks. Safe automation comes from trimming authority to match the exact narrow job, never from trusting good intentions.

## What to remember from part seven

Coding agents are configured, not hand built. Keep root instruction files under two hundred lines, non obvious and pruned regularly.

In mixed tool teams, store shared repository facts in one tool neutral file and keep tool specific wrappers minimal.

Separate guidance from locks and alarms: taste goes in instruction files, access boundaries go in deny first permission rules, and must always happen checks go in deterministic hooks mirrored in the build pipeline.

Test blocking hooks explicitly so you never mistake a fail open error code for a hard block.

Let the organization's managed policy decide the approved tools, the forbidden modes, the allowed servers and where data may go, with a reason beside each rule.

For background agents, write the brief for someone who cannot ask you anything, ask for evidence in the pull request, and start only as many tasks as you can review that day.

Use plan mode before non trivial edits, deny by default modes for unattended continuous integration, and disposable containers for bypass modes.

Move infrequent playbooks into skills with human only triggers for risky operations, and use read only subagents to isolate noisy logs.

Use multi agent orchestration only for large parallelizable jobs and turn it off afterwards. Keep MCP secrets in environment variables, and never expose write tokens or secrets to pipeline agents reading untrusted pull requests.