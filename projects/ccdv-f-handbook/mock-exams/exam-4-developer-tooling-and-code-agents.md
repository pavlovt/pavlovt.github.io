# Exam 4 — Developer Tooling and Code Agents

**53 questions · 120 minutes · closed book.**

Every scenario in this exam is drawn from engineering tooling built on Claude: repository analysis services, automated refactoring agents, CI integrations and code review assistants. Forty-four questions have four options and exactly one correct answer. Nine are multiple-response and are marked **(Select TWO)** or **(Select THREE)**; a multiple-response question scores only when every required option is chosen and no other. No partial credit. Answers and worked explanations are in the answer key at the back of the volume; do not consult it until you have finished.

Assume the Claude API on the current model generation unless a question names a specific model or version.

------------------------------------------------------------------------

## Section 1 — Applications and Integration

**E4.1** A code review service caches a digest of the repository and reads it on every review. The digest is regenerated after each merge, and the script lists the files in a different order every time. The hit rate is poor on busy days.

Which change helps most?

-   A. Put the diff before the digest, so that the diff is cached too.
-   B. Send the digest as a tool result instead of a cached block.
-   C. Generate the digest in a fixed order and refresh it on a schedule.
-   D. Add a merge counter to the top of the digest, so the cache can recognise the version.

**E4.2** A review assistant returns findings as JSON through `output_config.format`, and the team also enables citations so each finding can point at the source text it came from. Every request now returns 400.

What is wrong, and what should they do?

-   A. The two features cannot be combined; drop citations and add path and line fields.
-   B. Citations require the `structured-outputs-2025-11-13` beta header when used with a JSON schema.
-   C. Citations are available only on Claude Fable 5.2, so the service must change model.
-   D. Citations must be requested through `output_config` rather than on the document block.

**E4.3** An automated refactoring agent is asked to emit a fully rewritten source file of roughly 190,000 tokens in one response, and the caller sets `max_tokens: 200000`.

What happens, and what is the correct design?

-   A. The request succeeds, but the 1M context window leaves no room for the repository digest, so earlier turns are silently dropped.
-   B. The request is rejected, because the output cap is 128,000 tokens; emit the rewrite in smaller pieces.
-   C. `max_tokens` above the cap is silently clamped, so the file comes back truncated with no error.
-   D. The extended-output beta raises the synchronous cap to 300,000 tokens, so the caller should add that header.

**E4.4** A repository analysis service wants to load as much source code as possible into one request on a model with a 1M-token context window.

What must be taken into account when deciding how much code fits?

-   A. The system prompt, the tool definitions and the output use the same window.
-   B. Only the code counts, because output has a separate window of its own.
-   C. Only the code and the output count, because system prompts are free.
-   D. The window applies to each file separately, so the total does not matter.

**E4.5** Which TWO statements about structured outputs in a review pipeline are correct? **(Select TWO)**

-   A. Prefilling the assistant turn with `{` is the supported way to force a JSON body.
-   B. `output_config.format` requires no beta header on current models.
-   C. Structured outputs guarantee a schema-conformant body even when the model refuses the request.
-   D. The older `output_format` parameter is deprecated and now requires a beta header.
-   E. Strict tool use and structured outputs cannot appear in the same request.

**E4.6** To reduce variance between runs of an automated refactoring agent, an engineer sets `temperature: 0.2` on every Claude Opus 5.6 request. Every request now returns 400.

Why?

-   A. The permitted range on Opus 5.6 is 0 to 1 inclusive, and 0.2 is being sent as a string.
-   B. Temperature is ignored when extended thinking is active, so the error must come from elsewhere in the request.
-   C. Temperature must be nested inside `output_config` on current models.
-   D. `temperature` is deprecated, and a non-default value returns 400; use effort instead.

**E4.7** A CI integration sets `thinking: {"type": "enabled", "budget_tokens": 8000}` on Claude Opus 5.6 so that difficult reviews get more reasoning. The requests return 400.

What is the correct configuration?

-   A. Raise `budget_tokens` to at least 1,024 — 8,000 is valid, so the error lies elsewhere in the request.
-   B. Switch to `thinking: {"type": "adaptive"}` and make `max_tokens` a multiple of 1,024.
-   C. Remove `budget_tokens`, which returns 400, and set `output_config.effort` instead.
-   D. Move the `thinking` block into a batch request, where token budgets are still accepted.

**E4.8** A visual-regression step sends full-page screenshots at high resolution to check whether one button is still aligned. Hundreds of pages are checked on every run.

What is the most effective way to reduce image tokens?

-   A. Crop each screenshot to the area around the button.
-   B. Send the screenshots as base64 instead of by URL.
-   C. Convert the screenshots from PNG to JPEG at the same dimensions.
-   D. Ask for a shorter answer.

**E4.9** A UI review agent attaches 34 screenshots at 3,840 × 2,160 pixels to a single request.

What constraint does this hit?

-   A. A request may contain at most 20 images in total, so the agent must split the work into two requests.
-   B. With more than 20 images, no side may exceed 3,000 pixels; downscale them or split the request.
-   C. Images longer than 1,568 pixels on any edge are rejected regardless of how many there are.
-   D. Screenshots must be converted to a lossless format before more than 20 can be attached.

**E4.10** A code review service caches a long repository prefix. Which THREE of the following cause at least part of the previously cached prefix to be reprocessed? **(Select THREE)**

-   A. Adding a tool definition to the `tools` array.
-   B. Reading from a cache entry that an earlier request wrote.
-   C. Changing `tool_choice` from `auto` to `none`.
-   D. Appending a new user message after the final breakpoint.
-   E. Changing top-level `output_config.effort` from `high` to `medium`.
-   F. Keeping the system prompt byte-identical between requests.

**E4.11** A multi-tenant code assistant wants tenants to share as much cached prefix as possible. Its system prompt is assembled as: the tenant’s repository digest, then 9,000 tokens of shared review instructions, then the cache breakpoint. Cache hit rates are good within a tenant and zero across tenants.

What is wrong?

-   A. Cache entries cannot be shared between API keys, so cross-tenant reuse is impossible by design.
-   B. The repository digest should move into the `tools` array, which is cached per tenant.
-   C. Each tenant should be given its own breakpoint, up to the limit of four.
-   D. The tenant block comes first, so no two tenants share a prefix.

**E4.12** A repository agent sends the same long prefix on several requests within a few minutes.

How much reuse does a 5-minute cache entry need before it pays for itself?

-   A. A single later read is enough, because reads are far cheaper than normal input.
-   B. At least ten later reads, because a write costs ten times the normal input price.
-   C. At least one read per minute, or the write is billed again.
-   D. It never pays for itself; caching only improves latency.

**E4.13** A cost dashboard for a code assistant sums `input_tokens` from every response. The figure it reports is a small fraction of the input volume on the invoice.

Why?

-   A. `input_tokens` already includes cache reads, so the discrepancy must be in output tokens.
-   B. Cache writes are not billed, so only the reads are missing from the dashboard.
-   C. `input_tokens` counts only the tokens after the last cache breakpoint.
-   D. Cached tokens are billed to a separate meter that the Messages API does not report.

**E4.14** A monorepo agent connects nine MCP servers and loads all 240 of their tool definitions on every request. Engineers report that the agent often calls a near-miss tool, and the prefix is dominated by definitions.

What is the correct response?

-   A. The request will exceed the platform limit of 10,000 tools and must be split.
-   B. Defer most tools with the tool search tool, and keep the three to five most used loaded.
-   C. MCP tool definitions cannot be cached, so all 240 are reprocessed on every request; move them into the system prompt.
-   D. Each tool needs its own subagent, so the work should be split across 240 subagent definitions.

**E4.15** A CI webhook occasionally redelivers the same event, and the review service posts two reviews on the same commit.

How should the service make its Claude calls safe to retry?

-   A. Send the webhook delivery ID as an `anthropic-idempotency-key` header.
-   B. Set `custom_id` on the Messages API request so the server deduplicates it.
-   C. Enable the tool runner beta, which deduplicates retried tool loops.
-   D. Deduplicate on the webhook delivery ID before calling the API.

**E4.16** A nightly job writes a one-paragraph explanation for every open lint finding in a monorepo. The findings are simple, there are tens of thousands of them, and developers read the results the next morning.

Which setup is the best starting point?

-   A. Claude Haiku 5.5 through the Message Batches API.
-   B. Claude Fable 5.2 at `max` effort, one request at a time.
-   C. Claude Opus 5.5 in fast mode, so that the job finishes by midnight.
-   D. One subagent for each finding, started all at once.

**E4.17** Which TWO of the following cause a request on Claude Opus 5.6 to fail? **(Select TWO)**

-   A. `output_config: {"effort": "xhigh"}`
-   B. `output_config: {"format": {"type": "json_schema", "schema": {...}}}`
-   C. `temperature: 0`
-   D. `cache_control` with `"ttl": "1h"`
-   E. `thinking: {"type": "enabled", "budget_tokens": 8000}`
-   F. `tool_choice: "auto"`

**E4.18** A review service retries every 429 immediately in a tight loop and ignores response headers. Throughput collapses during peak hours.

What should it do?

-   A. Treat 429 as fatal and fail the build, since rate-limit errors are never retryable.
-   B. Raise `max_tokens`, since output tokens are the usual cause of a 429.
-   C. Honour `retry-after` when it is present, and back off otherwise.
-   D. Move to the Batches API, whose requests are exempt from rate limits.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E4.19** A platform team standardises every piece of developer tooling on Claude Fable 5.2 — code review, commit message drafting, lint explanation and release note generation — on the grounds that the best model should review the code.

What is the strongest objection?

-   A. Fable 5.2 cannot be used with the Agent SDK, so the code agents cannot run on it.
-   B. Most of these tasks are simple, so the model should fit each workload.
-   C. Fable 5.2 does not support tool use, so none of these agents can call tools.
-   D. Fable 5.2’s context window is too small to hold a repository digest.

**E4.20** A code review service on Claude Opus 5.6 writes long reviews that repeat the diff, praise good code and finish with a summary. Developers read only the findings.

Which change reduces cost and improves the reviews at the same time?

-   A. Ask for findings only, because output costs several times more than input.
-   B. Cut the diff in half, because input tokens cost more than output tokens.
-   C. Lower `max_tokens` until the summary no longer fits.
-   D. Ask for the full review twice and keep the better one.

**E4.21** A team sets `output_config.effort` to `"max"` on every request their CI tooling makes, including a step that rewrites a lint message into a single plain sentence. Latency per build rises sharply and costs roughly triple.

What is the right correction?

-   A. `max` is unavailable on Claude Haiku 5.5, so those requests are returning 400.
-   B. `max` forces extended thinking on, which is incompatible with structured outputs.
-   C. Effort is a hard token budget, so `max` will exhaust `max_tokens` on every request.
-   D. A one-sentence rewrite needs little effort; set a level per workload and keep it.

**E4.22** Which TWO statements about `output_config.effort` are correct? **(Select TWO)**

-   A. The levels are `low`, `medium`, `high`, `xhigh` and `max`.
-   B. Effort is configured inside the `thinking` object.
-   C. Opus 5.6, Sonnet 5.6 and Haiku 5.5 default to `medium`.
-   D. Setting effort explicitly to the model’s own default invalidates the prompt cache.
-   E. Effort is a hard cap on the number of output tokens.

**E4.23** A repository analysis on Claude Haiku 5.5 uses a large cached digest and a small uncached question. The team expected base rates, because the uncached part is tiny. The bill shows the higher long-prompt rates.

Why?

-   A. The question was billed as output, because it came after the cached part.
-   B. Prompt length includes cached tokens, so the request is over the threshold.
-   C. The higher rates apply to every request that uses caching on Haiku 5.5.
-   D. The digest was read from another model’s cache, which costs extra.

**E4.24** A team pins `claude-sonnet-5-6` in their CI configuration and asks what warning they will get before that identifier stops working.

What is the correct answer?

-   A. None is needed, because dateless identifiers roll forward automatically to the newest minor version.
-   B. Thirty days.
-   C. At least 60 days’ notice, because the ID is a fixed snapshot that will be retired.
-   D. Notice is given only to Priority Tier customers.

**E4.25** A capacity plan for a CI integration on Claude Haiku 5.5 assumes that cache reads count toward the input-tokens-per-minute limit, and provisions roughly fifteen times the throughput the team actually needs.

Is the assumption correct?

-   A. Yes — every Haiku model counts cache reads toward ITPM.
-   B. Yes for Haiku 5.5, but only above the long-context threshold.
-   C. No — no model counts cache reads toward ITPM.
-   D. No for Haiku 5.5, although an older Haiku model does count them.

**E4.26** A CI integration on Claude Haiku 5.5 sends one very small request for each changed line. It hits rate limits at busy times, although it uses only a small part of its token limits.

What is happening, and what helps?

-   A. The requests-per-minute limit is reached; put several lines into one request.
-   B. The input-token limit is the one being reached; shorten the prompts further.
-   C. The output-token limit is the one being reached; lower `max_tokens`.
-   D. No limit is being reached; the errors come from the CI system.

**E4.27** A team is deciding between synchronous and batch processing for two code-tooling workloads. Which TWO statements are correct? **(Select TWO)**

-   A. Batch requests are validated synchronously at submission, so shape errors surface immediately.
-   B. Batch may take up to 24 hours, so it cannot back a blocking check.
-   C. Batch supports `stream: true` so that a CI log can show progressive output.
-   D. The batch discount stacks with prompt caching, which suits a nightly repository pass.
-   E. A batch holds at most 1,000 requests.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E4.28** A refactoring agent built on the Agent SDK is run on developers’ laptops with `permissionMode: "bypassPermissions"` so that nobody has to approve each edit.

What is wrong with this?

-   A. `bypassPermissions` is available only in the Python SDK.
-   B. That mode is meant for isolated environments, not a real working tree.
-   C. `bypassPermissions` has no effect unless `allowedTools` is left empty.
-   D. `bypassPermissions` also disables hooks, which is the real risk.

**E4.29** A headless code agent must never prompt, and anything not explicitly pre-approved should be denied rather than silently allowed.

Which permission mode fits?

-   A. `plan`
-   B. `acceptEdits`
-   C. `auto`
-   D. `dontAsk`

**E4.30** A CI agent is given `max_turns=5`. The repair it is asked to perform genuinely needs seven rounds of tool calls before it can report.

What does the caller receive?

-   A. A `ResultMessage` with subtype `success`, carrying the partial work in `result`.
-   B. A `ResultMessage` with subtype `error_during_execution` and no `result`.
-   C. A `ResultMessage` with subtype `error_max_turns` and no `result`; the last two tool-use turns never ran.
-   D. A `ResultMessage` with subtype `error_max_budget_usd`, because turns and budget share one counter.

**E4.31** A `PreToolUse` hook blocks a `Bash` call that would run `git push`.

What does the agent see?

-   A. The tool does not run, and Claude receives the rejection message as the tool result.
-   B. The query ends with `error_during_execution`.
-   C. The tool executes and the hook’s message is appended to the result.
-   D. The rejection is invisible to Claude, which retries the identical call until `max_turns` is reached.

**E4.32** A CI runner wraps an Agent SDK query and must report accurately when a run does not finish. Which TWO statements are correct? **(Select TWO)**

-   A. The `result` field is populated only on the `success` subtype.
-   B. `error_max_turns` carries the partial text in `result`.
-   C. Every subtype carries `total_cost_usd`, `usage`, `num_turns` and `session_id`.
-   D. A single-shot `query()` ends quietly on an error subtype, so the caller only needs to read the subtype.
-   E. `error_max_budget_usd` guarantees that spend did not exceed the cap.

**E4.33** A CI orchestration agent spawns one review subagent per changed file. On a large refactor that is 300 files. No concurrency, depth or budget limits are set.

What is the correct criticism?

-   A. The SDK refuses more than 10 subagents per turn, so the design cannot run as written.
-   B. The defaults still allow an expensive tree; set `max_budget_usd` and lower caps.
-   C. Subagent spend is excluded from `total_cost_usd`, so the run cannot be costed at all.
-   D. Subagents cannot run in parallel, so the design gains nothing over a sequential loop.

**E4.34** A review subagent is defined with `tools: ["Read", "Grep", "Glob"]`. During a run it would be useful for it to call `Edit`.

What happens?

-   A. The subagent prompts the user for approval the first time it wants `Edit`.
-   B. The subagent receives a permission-denied tool result and tries again.
-   C. The subagent inherits `Edit` from the parent anyway, since `tools` only sets priority.
-   D. `Edit` is not in the subagent’s session, so there is no prompt and no error.

**E4.35** A code review orchestrator runs style, security and coverage subagents in parallel and wants to track and aggregate their results as they start and finish.

Which hooks are intended for this?

-   A. `PreToolUse` and `PostToolUse`
-   B. `UserPromptSubmit` and `Stop`
-   C. `SubagentStart` and `SubagentStop`
-   D. `PreCompact` and `Stop`

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E4.36** A repository analysis agent reads hundreds of files per run, and file contents dominate its context. The team enables `clear_tool_uses_20250919` with its defaults. Context pressure improves, but input cost rises rather than falling.

What explains it, and what should they change?

-   A. Each clear invalidates the cached prefix; set `clear_at_least` so that each one is worth it.
-   B. Context editing cannot be combined with prompt caching at all, so caching must be turned off.
-   C. The trigger must be expressed in `tool_uses` rather than `input_tokens`, which is the only supported form.
-   D. `keep` must be raised above 3, because below that the agent loses the ability to call tools.

**E4.37** A repository agent runs many tool calls in parallel, so its history contains long runs of `tool_use` blocks followed by long runs of `tool_result` blocks. An engineer fears that these blocks will quickly exhaust the 20-position cache lookback.

What does the documentation say?

-   A. Tool blocks are ignored, so only text blocks use the lookback.
-   B. Every block uses one position, so the fear is justified.
-   C. A consecutive run of the same kind of tool block counts as one position.
-   D. Tool blocks cannot be cached, so the lookback stops at the first one.

**E4.38** A code tooling service runs across several model tiers and enables `clear_thinking_20251015` without setting `keep`. Behaviour differs between tiers.

Why?

-   A. `keep` defaults to 1 on every model, so the difference must come from elsewhere.
-   B. The default for `keep` depends on the model, so it should be set explicitly.
-   C. `keep` accepts only integers, so the string “all” is invalid and silently ignored.
-   D. Thinking blocks cannot be cleared on current models, so the strategy is a no-op there.

**E4.39** Which TWO measures help keep a monorepo prefix cached across a long agent run? **(Select TWO)**

-   A. Use `"ttl": "1h"` on the prefix breakpoint, before any shorter TTLs.
-   B. Put the current git SHA at the top of the system prompt so every request is traceable.
-   C. Set `cache_control` on a deferred tool so it is pinned into the prefix.
-   D. Keep `output_config.effort` constant for the whole session.
-   E. Use five breakpoints so that the whole prefix is covered.

**E4.40** A code agent appends the full text of each file it reads to its system prompt, “so Claude never forgets what it has seen”. After twenty files, cost per turn has grown far faster than the context has.

What is wrong?

-   A. The system prompt is capped at 100,000 tokens, which the agent will exceed.
-   B. File content in the system prompt is not billed as input, so the cost model is wrong rather than the design.
-   C. System prompts cannot carry `cache_control`, so nothing is ever cached.
-   D. Each append to the system prompt invalidates the prefix; file content belongs in tool results.

**E4.41** A long-running refactoring agent should write down what it has established before older tool results are cleared from its context.

Which tool declaration enables that?

-   A. `memory_20250818`
-   B. `memory_20251015`
-   C. `context_memory_20250919`
-   D. `clear_tool_uses_20250919`

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E4.42** A team’s MCP code-search server keeps per-connection state established during `initialize`. After the 2026-07-28 revision, the handshake never arrives and clients see no tools.

What changed?

-   A. The server must downgrade its protocol version header to the previous revision.
-   B. Session state must now be carried in a cookie set during `initialize`.
-   C. The revision is stateless, and `server/discover` replaces `initialize`.
-   D. Stateful servers must register a webhook so the client can reconnect them.

**E4.43** A Python MCP server for a code index is being upgraded to the current revision. Which class does the server now subclass or instantiate?

-   A. `FastMCP2`
-   B. `MCPServer`
-   C. `StatelessServer`
-   D. `MCPApp`

**E4.44** A code agent’s `read_file` tool always returns the complete file. The agent usually needs a few functions, and its context fills up with source code it never uses.

What is the best change to the tool?

-   A. Let the tool take a line range and return only that part of the file.
-   B. Return the file as an image, because images use no context.
-   C. Remove the tool and paste the whole repository into the system prompt.
-   D. Return the file twice, so that the agent can find the right part more easily.

**E4.45** Which TWO statements about forced tool use in a code agent are correct? **(Select TWO)**

-   A. `tool_choice: "none"` returns 400 on current models.
-   B. `tool_choice: {"type": "any"}` returns 400 on Claude Opus 5.6.
-   C. The tool-use system prompt overhead is identical for `auto` and `any`.
-   D. Changing `tool_choice` between requests leaves cached message blocks intact.
-   E. Forced tool use cannot be combined with manual extended thinking.

**E4.46** A team is choosing between the two tool search variants for a code agent with a large MCP surface.

Which description is accurate?

-   A. Both variants take natural-language queries; the regex variant simply compiles them into patterns.
-   B. The regex variant allows patterns up to 500 characters and the BM25 variant queries up to 200.
-   C. Only the BM25 variant searches argument names and descriptions; the regex variant matches tool names alone.
-   D. The regex variant takes patterns, the BM25 variant takes natural language, and both search the same fields.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E4.47** A CI review agent reads the pull request title and description — which on this repository can come from any fork — into its prompt, and runs with `Bash` allowed so it can execute the test suite.

What is the correct criticism?

-   A. Pull request descriptions are sanitised by the forge, so no action is needed.
-   B. Text from a fork is untrusted: label it as data, and give the agent a minimal allow list.
-   C. The agent should run with `bypassPermissions` so that the human reviewer is never interrupted.
-   D. The risk is removed by raising `output_config.effort` to `max` so the model reasons past any injected instruction.

**E4.48** A parent agent reads the final report of a review subagent. What does Claude Code’s subagent output scanning do to that report?

-   A. It deletes any matched pattern from the subagent’s message.
-   B. It rewrites permission-configuration mentions to a safe placeholder.
-   C. It neutralises imitated tags and turn markers in place and adds a marker line.
-   D. It blocks delivery of the subagent’s final message entirely whenever any pattern matches.

**E4.49** Which TWO statements about hardening a code agent for CI are correct? **(Select TWO)**

-   A. `dontAsk` auto-approves anything that is not explicitly denied.
-   B. Hooks run inside the agent’s context window, so they should be kept short.
-   C. `bypassPermissions` cannot be used when running as root on Unix.
-   D. Deny rules are evaluated ahead of allow rules, and an allow rule cannot carve an exception out of a deny.
-   E. A tool left out of a subagent’s `tools` list triggers a permission prompt the first time it is wanted.

**E4.50** A repository’s CLAUDE.md contains a deployment token “so the agent doesn’t have to ask for it”.

What is the problem?

-   A. CLAUDE.md is loaded only in interactive sessions, so a CI run will never see the token and the deploys will fail.
-   B. The token is safe because CLAUDE.md content is prompt-cached rather than transmitted in full on every request.
-   C. The token should be moved to `.claude/settings.local.json`, which is never transmitted to the API.
-   D. The token is sent with every request and reaches every transcript; read it from a secret store instead.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E4.51** A platform team maintains a `/review-pr` custom slash command that loads a checklist and a set of conventions. They want to extend it with supporting files and a longer body, and ask where this kind of workflow now belongs.

What is the correct answer?

-   A. Custom commands are now merged into skills, so write it as a skill.
-   B. Custom slash commands remain a separate feature and can only live in `.claude/commands/`.
-   C. Slash commands were removed with no replacement, so the checklist must move into CLAUDE.md.
-   D. Slash commands can only be defined in managed policy settings.

**E4.52** A developer adds an allow rule to `.claude/settings.local.json` so that a particular `Bash` command runs without prompting. The rule has no effect. The organisation deploys managed settings that deny that command.

Why?

-   A. Local settings are the highest precedence, so the rule should work and the file must be malformed.
-   B. Project settings override local settings, so the rule belongs in `.claude/settings.json`.
-   C. Managed settings take precedence over every local setting.
-   D. Permission rules are not read from local settings at all.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E4.53** A team evaluates their review agent’s cost by reading `usage` and `total_cost_usd` from each run’s `ResultMessage`. The figures consistently come in below what the account is billed, and the gap grows on runs that delegate heavily.

What is the explanation?

-   A. `total_cost_usd` excludes cache reads, so the figure is always low.
-   B. `usage` covers only the main agent loop; the whole tree is reported in `modelUsage`.
-   C. `usage` is populated only on the `success` subtype, so failed runs contribute nothing.
-   D. Subagent spend is reported on each subagent’s own `ResultMessage` and must be summed by the caller, because nothing aggregates it.
