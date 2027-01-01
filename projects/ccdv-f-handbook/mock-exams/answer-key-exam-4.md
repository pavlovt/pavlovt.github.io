# Answer Key: Exam 4

## Section 1 — Applications and Integration

**E4.1 — C.** *(Applications and Integration)* A cache entry matches only an identical prefix. A fixed order avoids changes that mean nothing, and a schedule limits the real ones. A puts content that differs for every review at the front, which prevents any reuse. B gives up the cached prefix. D guarantees a new prefix after every merge.

**E4.2 — A.** *(Applications and Integration)* Structured output is incompatible with citations and the combination returns 400. The practical workaround is to make provenance part of the schema — a file path and a line range per finding — rather than relying on the citations feature. B names the beta header that belongs to the deprecated `output_format` parameter and has nothing to do with citations. C is false; citations are not model-exclusive. D invents a location for the citations flag.

**E4.3 — B.** *(Applications and Integration)* Current models accept at most 128,000 output tokens, so `max_tokens: 200000` is rejected outright. A rewrite of that size has to be emitted in pieces — per file, or per hunk — which is generally better engineering anyway because each piece can be validated. A confuses the input window with the output cap. C is wrong: the value is rejected, not clamped. D is the trap: the extended-output header that raises `max_tokens` to 300,000 applies to batch requests, not to synchronous ones, and it has no effect on Opus 5.6 and Sonnet 5.6.

**E4.4 — A.** *(Applications and Integration)* Everything in the request and the planned output have to fit in the same window, so the fixed parts and the output come first and the code takes what remains. B and C each leave out something that uses space. D invents a limit per file.

**E4.5 — B, D.** *(Applications and Integration)* `output_config.format` is first-class on current models and needs no beta header, while the older `output_format` parameter is deprecated and now requires the `structured-outputs-2025-11-13` header or it returns 400. A is false — prefill returns 400 from 4.6 onward. C is false: a refusal returns HTTP 200 with `stop_reason: "refusal"` and the body may not match the schema, because the refusal takes precedence. E is false; strict tool use and structured outputs can appear in the same request.

**E4.6 — D.** *(Applications and Integration)* `temperature`, `top_p` and `top_k` are deprecated from the 4.7 generation onward, and sending any non-default value returns 400. The replacement lever for how hard the model works is `output_config.effort`. A invents a range and a type error. B is false — temperature is not merely ignored, it is rejected. C invents a nesting that does not exist.

**E4.7 — C.** *(Applications and Integration)* On 4.7 and later, `thinking` with `budget_tokens` returns 400; reasoning depth is set through `output_config.effort` with values `low`, `medium`, `high`, `xhigh` or `max`, and effort sits at the top level, not inside `thinking`. A treats the error as a range problem. B invents a `max_tokens` multiple rule. D is false; batch applies the same validation, just asynchronously.

**E4.8 — A.** *(Applications and Integration)* The number of image tokens follows the pixel dimensions, and the check needs only a small part of each page. B changes how the image is delivered, not how it is counted. C changes the file size only. D reduces output tokens, not image tokens.

**E4.9 — B.** *(Applications and Integration)* There is no hard limit of 20 images; the rule is that once a request carries more than 20, no image dimension may exceed 3,000 pixels. At 3,840 × 2,160 the screenshots breach that, so the agent must downscale them or split the request so that each carries 20 or fewer. A states the limit as absolute. C quotes a resizing threshold from an earlier generation. D invents a format requirement.

**E4.10 — A, C, E.** *(Applications and Integration)* The invalidation hierarchy is tools → system → messages. Adding a tool definition (A) invalidates every level. Changing `tool_choice` (C) leaves tools and system cached but invalidates the message blocks. Changing top-level `output_config.effort` (E) likewise forces reprocessing, because effort is rendered into the prompt. B is the opposite of invalidation — a read refreshes the entry. D is normal operation: new content after the final breakpoint does not touch the cached prefix. F is the condition under which the prefix stays cached.

**E4.11 — D.** *(Applications and Integration)* A cache entry is keyed on an exact prefix, so anything tenant-specific placed first makes every tenant’s prefix unique from the first token and no sharing is possible. Reordering so that the 9,000 shared tokens come first, with a breakpoint after them and the tenant digest below, lets all tenants read one entry. A is false: sharing is governed by prefix identity within an organisation, not by key. B is wrong — the tools level sits above system and is not a storage area for digests. C would consume breakpoints without creating any shared prefix.

**E4.12 — A.** *(Applications and Integration)* A 5-minute write costs 1.25 times the normal input price, and a read costs a small fraction of it, so the first read already recovers the extra. B exaggerates the write price. C is wrong because the entry lasts five minutes from its last use. D ignores the lower price of reads.

**E4.13 — C.** *(Applications and Integration)* `input_tokens` reports only the tokens after the last cache breakpoint — the part that was not eligible for caching. Total input is `cache_read_input_tokens + cache_creation_input_tokens + input_tokens`, and on a service with a 180,000-token cached digest the uncached remainder is a tiny fraction of the whole. A has it backwards. B is false: cache writes are billed, at 1.25x or 2x. D invents a separate meter; all three figures are on the same `usage` object.

**E4.14 — B.** *(Applications and Integration)* Tool selection accuracy degrades once more than roughly 30 to 50 tools are available, and a multi-server surface of this size can consume tens of thousands of tokens of definitions on every request. Tool search is the documented answer: defer most tools with `defer_loading: true`, keep the three to five most used loaded, and let the model discover the rest. A misreads the 10,000-tool ceiling, which 240 is nowhere near. C is false — definitions are cacheable. D is not a thing.

**E4.15 — D.** *(Applications and Integration)* There is no idempotency key on the Messages API, so at-most-once behaviour has to be built in the calling service: record the webhook delivery ID, and skip the model call entirely if that ID has already been handled. A invents a header. B misapplies `custom_id`, which belongs to the Batches API and is unique only within a batch. C invents a deduplication property for the tool runner.

**E4.16 — A.** *(Applications and Integration)* The task is simple, large and not urgent, which points to the cheapest capable model and the 50% batch discount, checked on a sample first. B pays the highest price for a simple task. C pays extra for speed that nobody needs. D adds agent overhead to independent one-step requests and runs into the concurrency limit.

**E4.17 — C, E.** *(Applications and Integration)* `temperature` is deprecated from 4.7 onward and any non-default value — including 0 — returns 400 on Opus 5.6. `thinking` with `budget_tokens` likewise returns 400 on that generation. A is valid: `xhigh` is supported on Opus 5.6. B is valid; structured output is first-class. D is valid and in fact the recommended TTL for long shared prefixes. F is valid — `auto` works on every model; it is `any` and `tool` that are rejected here.

**E4.18 — C.** *(Applications and Integration)* A 429 is retryable, and when the response carries `retry-after` that value is how long to wait. Because the limit is enforced with a token bucket that refills continuously, a tight retry loop simply consumes each newly replenished token and keeps the service pinned at the limit. A throws away recoverable work. B is wrong — `max_tokens` does not count toward OTPM at all, only generated tokens do. D is false; batch has its own rate limits on both HTTP requests and queued requests.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E4.19 — B.** *(Model Selection and Optimization)* Opus 5.6 is the documented recommended default at \$4/\$20 per MTok, and Fable 5.2 at \$8/\$40 costs twice as much for both input and output. Commit message drafting and lint explanation are short, well-specified tasks that run perfectly well on Haiku 5.5 at a fraction of either. The error is picking one model for a fleet rather than matching model to workload. A, C and D are all simply false: Fable 5.2 works with the Agent SDK, supports tool use, and shares the 1M-token context window.

**E4.20 — A.** *(Model Selection and Optimization)* On Opus 5.6, output costs five times as much as input, so unread text is expensive, and shorter reviews are also easier to use. B reverses the prices and hides code from the reviewer. C cuts the text at an arbitrary point, possibly in the middle of a finding. D doubles the cost.

**E4.21 — D.** *(Model Selection and Optimization)* Effort is a behavioural signal, not a token budget: it buys reasoning depth at the cost of latency and tokens within each response. Rewriting a lint message into a sentence needs none of it, and because changing top-level effort between requests restarts the prompt cache, the fix is a level chosen per workload (`low` for lookups and rewrites, higher for refactors) and then held steady rather than tuned per request. A is false — `max` is available on Haiku 5.5. B is false; effort and extended thinking are independent, and structured outputs work with both. C is the misconception the question targets.

**E4.22 — A, C.** *(Model Selection and Optimization)* The five levels are `low`, `medium`, `high`, `xhigh` and `max`, and the defaults are `medium` on Opus 5.6, Sonnet 5.6 and Haiku 5.5 and `high` on Fable 5.2. B is wrong: effort lives in `output_config`, not inside `thinking` — putting it inside `thinking` is the most common mistake when migrating from `budget_tokens`. D is wrong: setting effort explicitly to the model’s default is equivalent to omitting it and does not invalidate the cache. E is wrong; `max_tokens` caps output, effort does not.

**E4.23 — B.** *(Model Selection and Optimization)* The 100,000-token threshold looks at the whole prompt, not just its uncached part, and the whole request then pays the higher rates. A is wrong because questions are input. C is wrong because caching alone does not trigger the tier. D is wrong because caches are not shared between models.

**E4.24 — C.** *(Model Selection and Optimization)* From version 4.6 onward model IDs are dateless, and a dateless ID is a fixed snapshot rather than an alias, so it will one day be deprecated like any other snapshot. Anthropic’s commitment is at least 60 days’ notice. A states the misconception the dateless scheme most often creates. B understates the window. D is false; deprecation notice is not a tier benefit, and Priority Tier is in any case closed to new purchase.

**E4.25 — D.** *(Model Selection and Optimization)* Cache reads do not count toward ITPM on current models; the documented exception is Claude Haiku 3.5, not Haiku 5.5. Cache writes and uncached input do count. Assuming otherwise inflates the apparent token rate by roughly the cache hit ratio, which is exactly the fifteen-fold over-provisioning described. A over-generalises from the Haiku 3.5 exception. B invents an interaction with the long-context tier. C overcorrects by denying the Haiku 3.5 exception.

**E4.26 — A.** *(Model Selection and Optimization)* Rate limits cover the number of requests as well as tokens, so many tiny requests can use up the request limit while the token limits stay almost untouched. Grouping sends the same work in fewer requests. B and C contradict the low token usage. D ignores the rate-limit errors.

**E4.27 — B, D.** *(Model Selection and Optimization)* Batch results are available when every request completes or after 24 hours, whichever comes first, which rules batch out of any check a developer is waiting on; and the 50% batch discount stacks with prompt caching, which is precisely what makes a nightly repository-wide pass cheap. A is false — batch `params` are validated asynchronously. C is false: `stream` is rejected in batch. E is false; a batch holds up to 100,000 requests or 256 MB.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E4.28 — B.** *(Agents and Workflows)* `bypassPermissions` runs all allowed tools without asking and is documented for CI, containers and other isolated environments where the agent cannot affect systems anyone cares about. On a developer’s working tree, `acceptEdits` auto-approves file edits and common filesystem commands while still gating other `Bash` commands, and `dontAsk` with an explicit allow list gives a fixed, headless tool surface. A is false — both SDKs have it, though the TypeScript SDK additionally requires `allowDangerouslySkipPermissions`. C invents a precondition. D is false; hooks continue to run.

**E4.29 — D.** *(Agents and Workflows)* `dontAsk` never prompts: tools pre-approved by permission rules run, calls that need no approval in `default` mode run, and everything that would otherwise prompt is denied. That is exactly “never prompt, deny by default”. `plan` blocks edits but still prompts through the approval callback. `acceptEdits` auto-approves edits, which is the opposite of deny-by-default. `auto` uses a model classifier to decide, which is not a fixed pre-approved surface.

**E4.30 — C.** *(Agents and Workflows)* `max_turns` counts tool-use turns only, so five of the seven needed turns run and the loop then stops with a `ResultMessage` of subtype `error_max_turns`. The `result` field is present only on `success`, so the caller gets no text. A is wrong on both counts. B names the subtype for an interrupted or cancelled run. D invents a shared counter; turns and budget are enforced independently.

**E4.31 — A.** *(Agents and Workflows)* A `PreToolUse` hook that rejects a call short-circuits it: the tool never executes and Claude receives the rejection as the tool result, so it usually tries a different route or reports that it could not proceed. Hooks run in the application process and consume no context window. B is false — a blocked tool does not end the query. C contradicts the point of `PreToolUse`. D is false; the rejection is delivered to Claude.

**E4.32 — A, C.** *(Agents and Workflows)* `result` holds the final text only on the `success` subtype, so a caller must always check the subtype before reading it; and every subtype carries `total_cost_usd`, `usage`, `num_turns` and `session_id`, which is what makes cost tracking and resumption possible after a failure. B contradicts A. D is false: a single-shot `query()` yields the error result and then raises. E is false — spend can overshoot the cap by the response that crossed it, plus running subagents.

**E4.33 — B.** *(Agents and Workflows)* The defaults bound the tree but do not make it cheap: depth defaults to 3 layers below the main agent and concurrency to 20 at once, so 300 file-level subagents will still run, twenty at a time, each making its own API calls. The controls are `max_budget_usd`, which counts subagent spend and refuses further spawns at the cap, plus explicit `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` and `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` values. A invents a per-turn limit. C is false — subagent spend is included in `total_cost_usd`. D is false; parallelism is one of the main reasons to delegate.

**E4.34 — D.** *(Agents and Workflows)* A tool left out of a subagent’s `tools` list is not present in that subagent’s session at all. There is no prompt and no error: Claude simply works with what it has. That is what makes `tools` a clean way to build a review agent that provably cannot write. A and B both assume the tool exists but is gated, which is how allow and deny rules behave, not how `tools` behaves. C inverts the field’s meaning.

**E4.35 — C.** *(Agents and Workflows)* `SubagentStart` and `SubagentStop` fire when a subagent spawns and completes, and are documented for exactly this — tracking and aggregating parallel task results. `PreToolUse` and `PostToolUse` fire per tool call and would see the Agent call but not the subagent lifecycle cleanly. `UserPromptSubmit` and `Stop` bracket the whole session. `PreCompact` concerns compaction.

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E4.36 — A.** *(Prompt and Context Engineering)* Clearing tool results rewrites the conversation, which invalidates the cached prefix from the point of the clear onward; every clear therefore pays cache-write costs again. With a default configuration on an agent that reads constantly, clears are frequent and each one frees relatively little, so the writes outweigh the savings. `clear_at_least` exists precisely to make each clear worth the invalidation, and `exclude_tools` protects results that must survive. B is false — the two features are designed to work together. C is false; both trigger forms are supported. D invents a constraint.

**E4.37 — C.** *(Prompt and Context Engineering)* Runs of the same kind of tool block are counted together, so parallel tool calls use far fewer positions than the number of blocks suggests. A goes too far: a run still counts as one position. B misses the grouping rule. D is wrong because tool blocks can be part of a cached prefix.

**E4.38 — B.** *(Prompt and Context Engineering)* The `keep` default for `clear_thinking_20251015` is model-specific: “keep all” on Opus 4.5 and later, Sonnet 4.6 and later, Haiku 5.5 and later, and the Fable and Mythos models, but “keep the last turn only” on earlier models. A service that spans tiers should therefore set `keep` explicitly rather than inherit two different behaviours. A denies the model-specific default. C is false: `"all"` is a valid value. D is false; the strategy applies on current models, and separately those models never invalidate thinking blocks through server-side context management.

**E4.39 — A, D.** *(Prompt and Context Engineering)* The 1-hour TTL keeps the prefix alive through the gaps in a long run, and when TTLs are mixed the longer-lived entries must come before the shorter-lived ones. Keeping top-level `output_config.effort` constant matters because changing it restarts the cache. B is the classic own goal: a volatile git SHA at the top of the system prompt makes every request’s prefix unique. C returns 400 — a deferred tool may not carry `cache_control`. E exceeds the limit of four explicit breakpoints.

**E4.40 — D.** *(Prompt and Context Engineering)* The invalidation hierarchy runs tools → system → messages, so every append to the system prompt invalidates the system level and everything below it. An agent that grows its system prompt once per file read is paying a full cache write on every turn. File content belongs in tool results, which sit in the message level below the cached prefix and which context editing can clear when they age out. A invents a cap. B is false — system prompt tokens are ordinary input. C is false; the system prompt is the most common place to put a breakpoint.

**E4.41 — A.** *(Prompt and Context Engineering)* The memory tool is declared as `memory_20250818`. When context approaches the clearing threshold, Claude is warned and can write what matters to memory files before the related tool results are cleared, which is exactly the behaviour described. B and C are invented version strings. D is the tool-result clearing strategy, which removes context rather than preserving it.

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E4.42 — C.** *(Tools and MCPs)* The 2026-07-28 MCP revision is stateless. `server/discover` replaces the `initialize` handshake, so a server that waits for `initialize` is never called; request-scoped data moves into per-request `_meta`; and sampling and logging are deprecated. Per-connection state has to be re-expressed as something the client sends on each request. A, B and D all try to preserve a session that the revision deliberately removes.

**E4.43 — B.** *(Tools and MCPs)* The Python server class was renamed from `FastMCP` to `MCPServer` in the same revision that made the protocol stateless. A, C and D are plausible-sounding names that do not exist in the SDK.

**E4.44 — A.** *(Tools and MCPs)* A tool that returns only what was asked for keeps the context small, and a clear description teaches the agent to request more when it needs it. B is wrong because images use tokens too. C makes the problem much larger. D doubles the waste.

**E4.45 — B, E.** *(Tools and MCPs)* Forced tool use (`any` and `tool`) returns 400 on Opus 5.6, Sonnet 5.6, Fable 5.2 and Mythos 5.2, and it cannot be combined with manual extended thinking on any model. A is false: `none` is supported everywhere. C is false — on Haiku 5.5, which still accepts forced choice, the tool-use system prompt costs 286 tokens for `auto`/`none` and 406 for `any`/`tool`. D is false; changing `tool_choice` invalidates the cached message blocks, though tools and system stay cached.

**E4.46 — D.** *(Tools and MCPs)* `tool_search_tool_regex_20251119` takes case-insensitive Python `re.search()` patterns up to 200 characters; `tool_search_tool_bm25_20251119` takes natural-language queries up to 500 characters. Both search tool names, descriptions, argument names and argument descriptions, and both return five matches by default with `limit` adjustable. A collapses the distinction. B swaps the two length limits. C invents a difference in search coverage.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E4.47 — B.** *(Security and Safety)* A pull request title and description from a fork is attacker-controlled text. It must be delimited and introduced as data rather than placed where it reads as instruction, and the agent’s tool surface should be the minimum the job needs — `dontAsk` with `Read`, `Grep` and `Glob`, say, with any test execution confined to an isolated runner. A is wishful; forges do not sanitise prose for prompt injection. C removes the remaining guardrails. D is not a security control; raising effort does not make a model immune to instructions in its input.

**E4.48 — C.** *(Security and Safety)* The scan modifies and never removes. A tag that only the harness emits is neutralised in place by inserting a backslash after the opening angle bracket; a line beginning `Human:` or `Assistant:` gets a backslash before the colon so it cannot imitate a turn boundary; and references to the permission configuration are deliberately left as written so the parent can see them. A `[harness: ...]` marker line naming the matched patterns is prepended for control-tag and permission-configuration matches, but not for turn markers. A, B and D each describe a deletion, rewrite or block that the scan explicitly does not perform.

**E4.49 — C, D.** *(Security and Safety)* `bypassPermissions` cannot be used when running as root on Unix, and deny rules are evaluated ahead of allow rules with an allow unable to carve an exception out of a deny. A inverts `dontAsk`, which denies anything that would otherwise prompt. B is false — hooks run in the application process and consume no context. E is false; a tool omitted from a subagent’s `tools` list is absent from the session, with no prompt and no error.

**E4.50 — D.** *(Security and Safety)* CLAUDE.md is project memory: its full content is sent with every request, it is prompt-cached, and subagents that do not set `omitClaudeMd` load it too. A credential there is therefore present in every session, every subagent context and every stored transcript, and is likely committed to the repository as well. It must be removed and the value read from the environment or a secret store at the point of use. A is false — CLAUDE.md loads in SDK and CI sessions through setting sources. B misunderstands caching, which stores the content rather than omitting it. C is false; local settings are read by Claude Code and can still end up in a request.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E4.51 — A.** *(Claude Code)* Custom slash commands have been merged into skills, so a workflow of this shape should be authored as a skill, which supports a longer body and supporting files while remaining invocable by name. B describes the previous arrangement. C is wrong: nothing was removed without replacement. D is false; skills and commands load from the project and user directories, not only from managed policy.

**E4.52 — C.** *(Claude Code)* Settings precedence runs managed settings, then command-line arguments, then local project settings, then shared project settings, then user settings. A managed deny therefore cannot be overridden by anything the developer writes locally — and on top of that, deny beats allow regardless of file. A inverts the order. B inverts the relationship between project and local settings. D is false; permission rules are read from local settings, they are simply outranked here.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E4.53 — B.** *(Eval, Testing, and Debugging)* The `usage` field on a `ResultMessage` covers only the main agent loop, which is why the gap widens precisely on runs that delegate. Whole-tree token and cost accounting comes from `modelUsage` in TypeScript and `model_usage` in Python, and in Python `total_cost_usd`, `usage` and `model_usage` are all typed as optional, so a harness must guard for `None` before reading them. A is false — cache reads are billed and counted. C is false: all subtypes carry `usage`. D is false; the aggregate exists, the team is just reading the wrong field.

------------------------------------------------------------------------

## Scoring

  Domain                             Questions   Your score
  ---------------------------------- ----------- -----------------
  Applications and Integration       18          \_\_\_ / 18
  Model Selection and Optimization   9           \_\_\_ / 9
  Agents and Workflows               8           \_\_\_ / 8
  Prompt and Context Engineering     6           \_\_\_ / 6
  Tools and MCPs                     5           \_\_\_ / 5
  Security and Safety                4           \_\_\_ / 4
  Claude Code                        2           \_\_\_ / 2
  Eval, Testing, and Debugging       1           \_\_\_ / 1
  **Total**                          **53**      **\_\_\_ / 53**

A score of 32–37 out of 53 (60–70%) on this exam is the expected range for a candidate who is ready for the real CCDV-F. Compare your per-domain rows with those from Exam 3 before moving on: a row that is weak in both exams is a gap in knowledge, while a row that is weak in only one is usually a gap in a particular scenario vocabulary rather than in the underlying material.
