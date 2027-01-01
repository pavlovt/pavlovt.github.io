# Exam 9 — Enterprise Knowledge and Retrieval

**Instructions.** This exam contains 53 questions and is timed at 120 minutes. It is a closed-book exam: no documentation, no API console. You do not need a calculator. Each question has exactly one correct answer unless it is marked **(Select TWO)** or **(Select THREE)**, in which case you must select exactly that many options to earn the mark — there is no partial credit. Answers and full explanations are in the answer key at the back of this volume.

**A note on difficulty.** This is a *hard-tier* exam. It is calibrated so that a well-prepared candidate scores between 50% and 60%. Your score here is a depth diagnostic, not a predicted result on the real CCDV-F exam — use the per-domain table at the end of the answer key to find where your understanding is thin, and do not read a low score as a verdict on your readiness.

------------------------------------------------------------------------

## Section 1 — Applications and Integration

**E9.1** An onboarding assistant caches a large runbook corpus. Editors correct small mistakes in the corpus throughout the day, and each correction is published at once. The cache hit rate drops during office hours. What is the best remedy?

-   A. Tell the editors to stop correcting mistakes.
-   B. Place the corpus after the user’s question, so that edits no longer matter.
-   C. Publish the corrections together at fixed times, to limit cache writes.
-   D. Lower the TTL, so that old versions disappear faster.

**E9.2** A team places the 120,000-token runbook corpus at the top of the system prompt, appends the current user’s retrieved chunks immediately after it, sets a single `cache_control` breakpoint after the retrieved chunks, and puts the question last. Cache hit rate in production is close to zero. What is wrong?

-   A. The 5-minute TTL expires between requests; switching to the 1-hour TTL would raise the hit rate.
-   B. The breakpoint sits after per-user content, so every request has a different prefix.
-   C. Prompt caching has a 20-block lookback, and the corpus spans more content blocks than that.
-   D. Cache writes count toward the input-tokens-per-minute limit, so the writes are being throttled.

**E9.3** A wiki assistant inserts the top 40 retrieved chunks into every prompt. Most of them have little to do with the question. Answers are slow and expensive, and they sometimes rely on the wrong chunk. Which change improves all three?

-   A. Raise the number of chunks to 80, so that the right one is always included.
-   B. Put the question in front of the chunks and repeat it after each one.
-   C. Raise the effort level, so that the model can ignore the noise.
-   D. Rank the chunks by relevance and send only the few best ones.

**E9.4** To make citation output reproducible across runs, an engineer sets `temperature: 0` on a Sonnet 5.6 request. The API returns 400. What is the correct reading?

-   A. `temperature` returns 400 on this model; pin the snapshot and hold the prompt fixed instead.
-   B. `output_config.effort` defaults to `medium` on Sonnet 5.6, and that level rejects sampling parameters.
-   C. Citations and `temperature` are mutually exclusive on all models.
-   D. Sampling parameters are only accepted when the model ID is a dated snapshot.

**E9.5** A knowledge assistant layers its prompt as (1) tool definitions, (2) a 40,000-token policy handbook, (3) a 90,000-token runbook corpus, (4) rotating per-user retrieval. Which **TWO** statements correctly constrain how prompt-cache breakpoints can be used here? **(Select TWO)**

-   A. Breakpoints may be placed only in the system prompt, not on tool definitions or on message content.
-   B. At most four cache breakpoints may be set on one request, which covers layers 1 to 3.
-   C. Changing the tool definitions invalidates only the tools segment, leaving the handbook and corpus caches intact.
-   D. Cache lookup walks back at most 20 content blocks from a breakpoint.
-   E. Each cache breakpoint must cover at least 5,000 tokens on current models.

**E9.6** A knowledge assistant runs long sessions. Its system prompt, tools and cached corpus never change in size, yet after many turns the requests no longer fit in the context window. Which part should the design control?

-   A. The system prompt, because it grows with every request.
-   B. The tool definitions, because each call adds a new one.
-   C. The conversation history, by summarising older turns.
-   D. The corpus, by loading a second copy when space runs out.

**E9.7** A grounding requirement says every answer must cite the wiki page it came from. A separate downstream consumer needs the answer as a JSON object with fixed fields. The team enables `citations` on each document block and sets `output_config.format` to a JSON schema. The API returns 400. What is the correct resolution?

-   A. The two features exclude each other, so the design must choose one of them.
-   B. Citations require the document blocks to be in the system prompt, where `output_config.format` does not apply.
-   C. The JSON schema must declare a `citations` property for the two features to coexist.
-   D. Citations are available only on `document` blocks sourced from the Files API, and these are inline.

**E9.8** A nightly job sends all 4,000 runbooks through the Message Batches API to refresh their summaries. On a typical day fewer than 50 runbooks are edited. What is the most effective way to cut the cost?

-   A. Run the job twice a night, so that each run is smaller.
-   B. Move from the Batches API to synchronous requests.
-   C. Ask for longer summaries, so that they last longer.
-   D. Submit only the runbooks that have changed since the last run.

**E9.9** A platform team uploads each department’s wiki export to the Files API and hands the resulting `file_id` to that department’s assistant, treating the opaque identifier as the access control. What is the flaw?

-   A. Files expire after at most 90 days, so the identifiers will eventually stop resolving and access will fail open.
-   B. Files are scoped to the workspace, so any key with access to it can read them; use one workspace per department.
-   C. The Files API requires the `files-api-2025-04-14` beta header, which the assistants are not sending.
-   D. Uploaded files are never downloadable, so departments cannot verify what they were given.

**E9.10** Runbooks go stale faster than they are retired. The assistant confidently walks a new hire through a decommissioned failover procedure, citing it correctly. What is the most direct fix?

-   A. Raise `output_config.effort` to `max` so the model reasons harder about whether a procedure is current.
-   B. Add a system-prompt line stating the model’s knowledge cutoff and warning that anything newer may be missing.
-   C. Send each document’s last-reviewed date with its text, and leave out documents past their review date.
-   D. Move to Opus 5.6, whose greater capability reduces hallucination on procedural content.

**E9.11** A large corpus is cached with the default 5-minute TTL. Requests arrive steadily, one about every six minutes. Every request reports a cache write, and none reports a read. What should be changed?

-   A. Nothing: a write on every request is how caching normally works.
-   B. Use the 1-hour TTL, so that the entry outlives the gaps.
-   C. Move the corpus to the end of the prompt.
-   D. Send a second copy of each request immediately after the first.

**E9.12** Cache hit rate collapsed after a deploy and nobody knows which layer changed. Which **TWO** steps use the documented cache diagnostics correctly? **(Select TWO)**

-   A. Send `diagnostics.previous_message_id` on the follow-up request and read `diagnostics.cache_miss_reason` on the response.
-   B. Read `usage.cache_miss_reason`, which is present on every response whether or not diagnostics were requested.
-   C. A `cache_miss_reason` of `tools_changed` points at an edited tool definition, which invalidates everything below the tools segment.
-   D. A `cache_miss_reason` of `model_changed` can be ruled out, because changing `output_config.effort` is not a model change and does not restart the cache.
-   E. Set `diagnostics.cache_debug: true` to have the API return the cached prefix it matched against.

**E9.13** An API gateway retries Messages API calls on 529 with an identical payload. The audit log begins showing duplicate answers against single user questions. What is the correct fix?

-   A. The API has no idempotency key, so the caller must deduplicate the audit write.
-   B. Set `stream: false` on retries so the gateway can detect duplicate completions.
-   C. Supply the Batches API `custom_id` on the Messages API call so the service deduplicates.
-   D. Pin `output_config.effort` so responses are deterministic and duplicates are harmless.

**E9.14** A wiki assistant fills almost the whole context window of a current model with documents and then asks for a very long answer. What is the most likely result?

-   A. The request is rejected, because the output limit must always fit in the window.
-   B. The oldest documents are removed automatically to make room for the answer.
-   C. The answer is moved to a second context window.
-   D. The answer stops early with `stop_reason: "model_context_window_exceeded"`.

**E9.15** A team A/B tests `output_config.effort: low` against `high` by alternating the setting request by request against the same cached 200,000-token corpus. Hit rate is near zero. Why?

-   A. `effort` must be set inside the `thinking` block, and setting it at the top level silently disables caching.
-   B. Alternating effort does not affect the cache, but it does double output tokens, which is what the cost graph is actually showing.
-   C. Changing the effort between requests restarts the prompt cache; run the arms as separate cohorts.
-   D. `low` effort disables prompt caching entirely.

**E9.16** Production pins `claude-sonnet-5-6`. The team believes this floats to the newest Sonnet release. What is the correct understanding?

-   A. Dateless identifiers are aliases and do float to the newest snapshot, so no action is needed.
-   B. A dateless ID is a fixed snapshot, so moving to a new model is an explicit change.
-   C. Aliases exist but resolve only within a major version, so the pin floats across 5.x but not into 6.x.
-   D. The model identifier is ignored whenever a matching cached prefix is present.

**E9.17** Capacity planning for a Monday-morning onboarding surge. Someone proposes buying Priority Tier capacity. What should the team do?

-   A. It is not available for current models; use the Batches API, caching and backoff.
-   B. Purchase Priority Tier per workspace and attach it to the onboarding workspace only.
-   C. Priority Tier is granted automatically above an organisation spend threshold, so confirm the threshold.
-   D. Priority Tier applies automatically to requests that hit a warm prompt cache.

**E9.18** Which **THREE** statements are true of the Message Batches API as used for the nightly runbook summarisation job? **(Select THREE)**

-   A. `stream: true` is accepted and streams each result as it completes.
-   B. Results are returned in arbitrary order, and `custom_id` is the only reliable key for joining a result back to its input.
-   C. Batch requests bypass the input-tokens-per-minute rate limit entirely.
-   D. The 50% batch discount stacks with prompt caching.
-   E. A batch expires 24 hours after it is created.
-   F. `max_tokens: 0` may be used to price a request without generating output.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E9.19** A long-context runbook service sends prompts of well over 100,000 tokens. The team rejects Claude Haiku 5.5, because its long-prompt rate is higher than its base rate, and chooses Claude Sonnet 5.6 as “the cheaper option”. What is the best correction?

-   A. The team is right: above the threshold, Haiku 5.5 costs more than Sonnet 5.6.
-   B. Haiku 5.5 cannot accept prompts of this length, so the question does not arise.
-   C. The two models cost the same above the threshold, so either will do.
-   D. Haiku 5.5 is still cheaper at its higher rate, so quality should decide.

**E9.20** A new team is building a grounded wiki assistant and has no eval set yet. What is the documented starting point?

-   A. Haiku 5.5, the cheapest model, escalating only on observed failures.
-   B. Fable 5.2, the most capable model, stepping down once quality has been measured.
-   C. Opus 5.6, and then a step down wherever an eval set shows that quality holds.
-   D. Sonnet 5.6, because its price sits in the middle of the range and hedges both directions.

**E9.21** To save money, a team lowers the effort for its wiki assistant from `high` to `medium`. Simple lookups are as good as before, but questions that need several documents get weaker answers. What is the best next step?

-   A. Return to `high` for everything, because one setting must serve every question.
-   B. Use `high` only for the multi-document questions, on a separate path.
-   C. Keep `medium` and add “think harder” to every question.
-   D. Lower the effort further, because the simple lookups did not suffer.

**E9.22** A team runs every wiki lookup on Fable 5.2 (\$8 / \$40) on the grounds that “accuracy matters most”. What is the strongest objection?

-   A. It picks the most expensive model without an eval; start from Opus 5.6 and measure.
-   B. Fable 5.2 does not support prompt caching, so a large corpus cannot be cached behind a breakpoint.
-   C. Fable 5.2 has a smaller context window than Sonnet 5.6, so the corpus will not fit.
-   D. Fable 5.2 does not support citations, so its answers cannot be traced to a page.

**E9.23** Which **TWO** changes reduce cost on a grounded knowledge assistant without changing the model? **(Select TWO)**

-   A. Lower `temperature` so the model generates shorter answers.
-   B. Set `max_tokens: 0` on requests that only need a retrieval lookup.
-   C. Cache the stable corpus and put the per-user retrieval after it.
-   D. Prefill the assistant turn with the expected answer prefix so generation is shorter.
-   E. Send the non-interactive work through the Message Batches API.

**E9.24** A team compares models for reading a large cached corpus. It ranks them by their cache-read multiplier and chooses the model with the lowest one. Why can this ranking mislead?

-   A. Multipliers change every day, so no comparison is possible.
-   B. The multiplier applies only to the first read of the day.
-   C. Cache reads are free on all models, so the multiplier has no effect.
-   D. The multiplier is a share of each model’s own, different input price.

**E9.25** A new hire asks the assistant about a travel policy that changed in November 2026. What is the correct design response?

-   A. Route policy questions to Opus 5.6, whose knowledge cutoff is later than the other models’.
-   B. The change is newer than the models’ knowledge cutoff, so it must come from retrieval.
-   C. Raise `output_config.effort` to `max` so the model recalls the November revision.
-   D. Move to the 1M context window so more of the policy history fits in a single request.

**E9.26** The snapshot a service depends on is announced for deprecation. What is the minimum planning window, and what does the team owe the migration?

-   A. 30 days; pin to a dateless alias so the upgrade happens automatically at the cutoff.
-   B. 90 days; after the date, requests fall back to the nearest live snapshot.
-   C. At least 60 days; the ID must be changed in code and the evals re-run.
-   D. There is no minimum notice; snapshots are withdrawn as capacity is reclaimed.

**E9.27** A router sends questions under 15 words to Haiku 5.5 and longer questions to Opus 5.6. Costs are higher than modelled and quality is uneven. What is wrong?

-   A. Question length does not show difficulty, and the rule ignores the retrieved text that drives the cost.
-   B. Haiku 5.5 cannot accept more than 100,000 input tokens, so the long retrievals are being rejected.
-   C. Routing decisions must themselves be made by a model; a word-count heuristic cannot be evaluated.
-   D. Opus 5.6 defaults to `medium` effort while Haiku 5.5 defaults to `high`, so the router inverts the intended quality ordering.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E9.28** An onboarding agent built on the Agent SDK sets `max_turns: 6`. What does this bound?

-   A. The total number of assistant and user messages exchanged in the run.
-   B. The number of model invocations, including the final text-only answer.
-   C. The number of distinct tools the agent is permitted to call.
-   D. Tool-use turns only, not the final text answer.

**E9.29** An engineer sets `max_budget_usd` on an onboarding agent and assumes that a request which would exceed the budget is refused before it is sent. What happens in reality?

-   A. The assumption is right, because the SDK calculates the cost in advance.
-   B. The response is cut off at the exact point where the budget ends.
-   C. The request runs normally, and the run ends once its cost is known.
-   D. The run goes on until `max_turns` is reached, because the budget is only advice.

**E9.30** An onboarding orchestrator spawns a domain researcher, which spawns a wiki searcher, which spawns a citation checker, which spawns a formatter. The formatter never runs. Why?

-   A. Subagent concurrency defaults to 20, which this chain exceeds.
-   B. Subagent depth defaults to 3, so the fourth level of spawning is not created.
-   C. Subagents cannot call tools, so the wiki searcher never produces anything for the chain to pass on.
-   D. Each spawned subagent restarts the parent’s prompt cache, and the run exhausts its budget before reaching the formatter.

**E9.31** A long-running runbook agent enables `clear_tool_uses_20250919` with its default settings. When does it fire and what survives?

-   A. Past about 100,000 tokens, it keeps the 3 most recent tool results.
-   B. It triggers at 50% of the context window and keeps the 10 most recent pairs.
-   C. It triggers on every turn and keeps only the single most recent pair.
-   D. It triggers at 100,000 tokens and clears thinking blocks before tool results by default.

**E9.32** Which **TWO** statements about context management on a long-running knowledge agent are correct? **(Select TWO)**

-   A. Context editing rewrites the cached prefix in place, so the prompt cache survives the edit intact.
-   B. When both clearing strategies are enabled, thinking blocks are cleared first.
-   C. `clear_tool_uses_20250919` clears tool *definitions* as well as tool results.
-   D. The memory tool keeps notes outside the context, so they survive clearing.
-   E. Context editing cannot be combined with prompt caching.

**E9.33** A workflow starts one subagent for each of 140 wiki sections and leaves the concurrency setting at its default. An engineer expects the whole job to take as long as one section. What should the engineer expect instead?

-   A. Exactly that, because all subagents run at the same time.
-   B. A failure, because no more than 100 subagents can be used in one run.
-   C. One section at a time, because subagents never run in parallel.
-   D. Several rounds of work, because at most 20 subagents run at once.

**E9.34** An agent answers a multi-part onboarding question by issuing a fresh retrieval call for each sub-question, frequently pulling back the same three runbooks. Over 11 turns the context reaches 400,000 tokens and answers begin to contradict earlier ones. Which **TWO** changes address the actual problem? **(Select TWO)**

-   A. Make the retrieval tool skip sections already present in the conversation.
-   B. Raise `max_turns` so the agent has room to reconcile the contradictions itself.
-   C. Set `tool_choice: "any"` so the agent is forced to re-retrieve before every sub-answer.
-   D. Clear older tool results, and keep the conclusions with the memory tool.
-   E. Move to Haiku 5.5 so that carrying a 400,000-token context is cheaper.

**E9.35** The onboarding assistant should remember across sessions which runbooks a given new hire has already been walked through. What is the right mechanism?

-   A. Keep the list in the system prompt and rewrite the prompt at the start of each session.
-   B. Rely on the 1M context window to hold the full history of the onboarding.
-   C. Use the memory tool, which keeps notes outside the context window.
-   D. Store the list in the Files API and pass the `file_id` on every session.

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E9.36** Where should the user’s question sit relative to the retrieved wiki documents?

-   A. Documents first and the question last, which the documentation’s own tests support.
-   B. The question first, so the model knows what it is looking for as it reads.
-   C. The question both before and after the documents, to anchor attention at both ends.
-   D. The question in the system prompt, with only documents in the user turn.

**E9.37** To force every answer to open with a citation marker, a team appends an assistant turn containing the text `[source:`. The API returns 400. What is the correct reading?

-   A. Assistant prefill must be a complete sentence, and a bare bracket is rejected as malformed.
-   B. Prefill returns 400 on this model, so state the format in the instructions.
-   C. Prefill is incompatible with prompt caching, and the corpus here is cached.
-   D. Prefill requires `output_config.effort: low`, which this service does not set.

**E9.38** Over two years, an assistant’s system prompt has grown to 60 rules, added one by one after individual complaints. Some rules contradict each other, and the assistant now follows them unevenly. What is the best way forward?

-   A. Add a rule saying that all the other rules are important.
-   B. Copy all the rules into every user message as well.
-   C. Move to a larger model, so that contradictions no longer matter.
-   D. Merge the rules into a short, consistent set, and test it.

**E9.39** Which **TWO** measures most directly reduce ungrounded answers in a wiki assistant? **(Select TWO)**

-   A. Instruct the model to be concise.
-   B. Tell the model to answer only from the documents, or to say they lack it.
-   C. Raise `max_tokens` so answers are never truncated part-way through a citation.
-   D. Add “do not hallucinate” to the system prompt.
-   E. Enable citations on the document blocks.

**E9.40** A team adds a line reading `Today is {date}` to the system prompt and expects the model to start flagging stale runbooks. It does not. What is the correct diagnosis?

-   A. Each document needs its own review date for comparison, and a daily date also invalidates the cache.
-   B. The date belongs in the final user turn, where it stays outside the cached prefix; that change alone solves the problem.
-   C. The model’s knowledge cutoff means it cannot reason about dates after that point.
-   D. The current date should be exposed as a tool the model calls when it needs it.

**E9.41** A prompt assembles 60 retrieved chunks and repeats the question both before and after them, to “anchor” it. Answers drift noticeably toward the first few chunks. What is the diagnosis?

-   A. Repeating the question doubles its token cost, which is the main harm here.
-   B. Sixty chunks exceeds the 20-block cache lookback, so the chunks are never matched.
-   C. The leading copy frames the reading; keep one copy, at the end.
-   D. The chunks are not sorted by relevance descending, so the strongest evidence is buried.

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E9.42** To guarantee the assistant always searches before answering, an engineer sets `tool_choice: {"type": "tool", "name": "search_wiki"}`. The API returns 400. What is the correct approach?

-   A. `tool_choice` may be set only when exactly one tool is defined on the request.
-   B. Forced choice returns 400; run the search in code before the model call.
-   C. The named tool must be the first entry in the `tools` array.
-   D. `tool_choice` cannot be combined with prompt caching, which this service uses.

**E9.43** A wiki search tool returns an empty list when nothing matches. The assistant then often answers from general knowledge, as if the wiki had confirmed it. Which change to the tool helps most?

-   A. Return the most recent article instead, whatever its subject.
-   B. Return an HTTP error page as the tool result.
-   C. Remove the tool when it finds nothing.
-   D. Return a clear message, such as “no matching articles found”.

**E9.44** A wiki MCP server is being migrated to the stateless 2026-07-28 revision. What changes?

-   A. `server/discover` replaces `initialize`, and context moves into `_meta`.
-   B. `initialize` is retained but must be re-sent on every request.
-   C. Sampling is retained and becomes the only supported way to pass per-request context.
-   D. A persistent session identifier header becomes mandatory on every call.

**E9.45** A wiki MCP server uses sampling to call back into the client’s model and re-rank search results before returning them. What is wrong with this design?

-   A. Sampling calls are billed to the server operator rather than the client, which hides the cost.
-   B. Sampling cannot return structured output, so the ranking cannot be parsed reliably.
-   C. Sampling is deprecated in the 2026-07-28 revision; ranking belongs in the server itself.
-   D. Sampling requires `tool_choice: "any"`, which now returns 400 on current models.

**E9.46** Which **TWO** statements about prompt caching and tool definitions are correct for a wiki assistant? **(Select TWO)**

-   A. Changing the tool definitions also invalidates the system and message caches.
-   B. Reordering the entries in the `tools` array has no effect on the cache.
-   C. Adding one tool re-writes the entire cached prefix.
-   D. Tool definitions cannot carry a cache breakpoint.
-   E. Tool results are excluded from the cached prefix by design.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E9.47** A retrieval service runs its vector search unscoped across the entire corpus, takes the top 20 chunks, and passes them to the model with a system-prompt instruction to ignore any document whose access list does not include the current user. What is wrong?

-   A. Twenty chunks is more than the model can use well, and the dilution is what degrades answers.
-   B. Unauthorised documents reach the context at all; the retrieval query must filter by entitlement.
-   C. The access list should itself be cached so that it does not invalidate the prefix on every request.
-   D. The instruction should be repeated in the final user turn, where the model attends to it more reliably.

**E9.48** Why is the instruction “only use documents the user is allowed to see” not an access control?

-   A. Because the system prompt is cached and the instruction may go stale relative to the access lists.
-   B. Because instructions consume tokens that would otherwise be available for retrieved documents.
-   C. Because the model cannot read access-control metadata attached to a document.
-   D. It is only an instruction; the content is already in the context and can still leak.

**E9.49** Which **TWO** belong in an access-scoped retrieval design? **(Select TWO)**

-   A. Pass the user’s entitlement list into the system prompt so the model can apply it while reading.
-   B. Resolve entitlements on the server from the session, and filter the retrieval query by them.
-   C. Log every retrieved chunk so that unauthorised disclosures can be identified afterwards.
-   D. Keep partitions in separate Files API workspaces, because files are workspace-scoped.
-   E. Hash document identifiers so that an identifier the user is not entitled to cannot be guessed.

**E9.50** A knowledge platform keeps every department’s uploaded exports in a single Files API workspace. What is the correct isolation design?

-   A. One workspace per tenant with its own keys, and no `file_id` accepted from users.
-   B. Set a short `expires_in_seconds` on every upload so that files cannot be read for long.
-   C. Mark each uploaded file non-downloadable so that cross-department reads are blocked.
-   D. Rely on the 1 TB per-organisation storage limit to force departments into separate accounts.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E9.51** The knowledge-platform team wants every engineer’s Claude Code session in the retrieval-service repository to know the service’s conventions — chunking rules, the entitlement filter contract, and the eval command. Where do those conventions belong?

-   A. Pasted into each session as the first message of the conversation.
-   B. In a skill that an engineer invokes by name when they need it.
-   C. In a `CLAUDE.md` at the repository root, loaded in every session.
-   D. In the user-level settings file, so they apply in every project the engineer opens.

**E9.52** Project settings deny `Bash(curl:*)`. An engineer adds an allow rule for `Bash(curl https://wiki.internal/*)` so that the wiki can be queried during development. What happens?

-   A. The more specific allow rule wins and the wiki calls are permitted.
-   B. Deny takes precedence over allow, so the deny must be narrowed.
-   C. The rules conflict, so Claude Code prompts the user on each invocation.
-   D. User-level settings override project-level settings, so the allow applies.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E9.53** An eval suite for the onboarding assistant consists of the 200 most frequently asked onboarding questions, scored nightly by an LLM judge against the current wiki. Every question passes. Production complaints continue. What is the central flaw?

-   A. 200 questions is too small a sample to detect regressions reliably.
-   B. LLM judges are unreliable on grounded answers and should be replaced with human scoring.
-   C. Nightly is too infrequent; the suite should run on every deploy.
-   D. It contains only questions that already work, so it cannot detect the real failures.
