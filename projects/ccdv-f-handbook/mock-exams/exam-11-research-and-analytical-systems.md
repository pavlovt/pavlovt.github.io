# Exam 11 — Research and Analytical Systems

**53 questions · 120 minutes · closed book · answers in the back**

Every scenario in this exam takes place inside **Polaris Scholar**, a hosted research platform that ingests scientific literature, runs long-context synthesis across large corpora, and drives multi-step analytical agents on behalf of research groups. You do not need any domain science to answer these questions: the science is set dressing, and the engineering is what is being tested.

This is the hardest tier in Volume III. A score here is a depth diagnostic, not a predicted exam result — treat anything you miss as a map of where to read next, not as a forecast.

Unless a question says otherwise, assume the Claude API (not Bedrock or Google Cloud), current model pricing, and default SDK behaviour.

------------------------------------------------------------------------

## Section 1 — Applications and Integration

**E11.1.** Polaris Scholar screens abstracts and stores the model’s JSON answer. A few answers cannot be parsed, because they end in the middle of an object. The requests themselves succeeded.

What should the job do before it parses an answer?

A. Add the missing brackets automatically and accept the result. B. Ask the model whether its answer was complete. C. Check `stop_reason`, and treat `max_tokens` as an incomplete answer. D. Ignore the failures, because broken JSON means the abstract was irrelevant.

------------------------------------------------------------------------

**E11.2.** A Polaris Scholar endpoint on Claude Haiku 5.5 reads a cached methods corpus of about 120,000 tokens on every request. The cost forecast uses Haiku’s base rates.

Why is the forecast too low?

A. The prompt is over 100,000 tokens, so the whole request pays the higher rates. B. Haiku 5.5 cannot cache more than 100,000 tokens, so the rest is billed as output. C. Cached tokens are billed twice: once when read and once when used. D. Base rates apply only during the first month of use.

------------------------------------------------------------------------

**E11.3.** *(Select TWO)* An engineer describes the nightly reprocessing job: “We submit 60,000 synthesis requests as a single batch. A worker reads the results stream in order and writes row *i* of the results to paper *i* of the input manifest. For the 4,000 requests where we only want a token count and no generation, we set `max_tokens: 0`. We poll until the batch completes, then archive the results.”

Which TWO statements identify real defects in this plan?

A. A single batch may not exceed 100,000 requests, so 60,000 is over the limit and the batch will be rejected. B. Batch results come back in arbitrary order, so positional matching will mis-assign them; match by `custom_id`. C. `max_tokens: 0` is rejected by the Batches API, so those 4,000 requests cannot run. D. Batch results are retained for only 24 hours, so archiving after polling is too late. E. Prompt caching cannot be combined with the Batches API, so the job loses all cache savings. F. A batch that has not completed within 24 hours is cancelled, so polling is pointless.

------------------------------------------------------------------------

**E11.4.** A Polaris Scholar request is assembled as follows: a tool definitions block with a cache breakpoint; a system prompt with a cache breakpoint; three corpus blocks, each with its own cache breakpoint; and the final user turn with a cache breakpoint. The engineer’s reasoning is that finer-grained breakpoints let partial corpus changes reuse more of the prefix.

What is the primary problem?

A. Cache breakpoints placed on tool definitions have no effect, because tools are never cached. B. The request specifies six cache breakpoints, exceeding the maximum of four, so it is rejected. C. Breakpoints on the final user turn are ignored, so the last block is never cached. D. Corpus blocks must be placed after the user turn for the breakpoints to take effect.

------------------------------------------------------------------------

**E11.5.** A Polaris Scholar session keeps a large corpus in a 5-minute cache entry. Analysts send a query every minute or two for several hours. An engineer wants to rewrite the entry every five minutes to keep it from expiring.

Is this necessary?

A. Yes, because an entry always ends five minutes after it was written. B. No, because each read refreshes the entry’s lifetime at no extra charge. C. Yes, because the corpus must be sent again after every tenth read. D. No, because entries never expire while a session is open.

------------------------------------------------------------------------

**E11.6.** Polaris Scholar’s ingestion worker wraps every call in a retry policy: on any HTTP 429 it waits with exponential backoff and jitter and retries up to eight times. During a month-end crunch the worker spends forty minutes in a retry loop and completes no work, and the on-call engineer finds every response body contains `error.details.error_code == "enforced_spend_limit_reached"`.

What should the retry policy do differently?

A. Honour the `retry-after` header on that response instead of using its own backoff schedule. B. Increase the backoff ceiling, because spend-limit 429s clear on a longer cycle than rate-limit 429s. C. Switch those requests to the Batches API, where spend limits are not enforced. D. Treat a 429 with that error code as non-retryable and surface it immediately.

------------------------------------------------------------------------

**E11.7.** A figure-extraction step sends a page with eight small panels as a single image. Claude often confuses the panels, and the small labels are difficult to read.

Which change is most likely to help?

A. Ask the question before and after the image. B. Enlarge the whole page to twice its size. C. Lower the effort level, so that the model looks only once. D. Crop the panels into separate images, and label each one.

------------------------------------------------------------------------

**E11.8.** A Polaris Scholar feature produces a full machine-readable extraction of a 400-page monograph in a single response. The design document specifies a streaming request on Sonnet 5.6 with `max_tokens` set to 200,000, on the grounds that the 1M context window makes the output length affordable.

What is wrong?

A. Streaming responses are capped at 64K tokens regardless of `max_tokens`. B. `max_tokens` above 100,000 requires the Batches API. C. The maximum output is 128K tokens; the extraction must be split into several responses. D. The 1M context window is shared between input and output, so a 200,000-token output leaves too little room for the monograph.

------------------------------------------------------------------------

**E11.9.** Polaris Scholar’s job runner submits each analysis step with a UUID in a header, and on a network timeout re-submits the same step with the same UUID, “so the API will de-duplicate it.” Engineers notice duplicate charges and duplicate rows after transient network failures.

What is the correct diagnosis?

A. The UUID must be sent as `custom_id` rather than a header for de-duplication to apply. B. De-duplication only applies within a single 5-minute cache window, which the timeout exceeded. C. De-duplication applies on the Batches API but not on streaming requests. D. The API has no idempotency key, so the job runner must remove duplicates itself.

------------------------------------------------------------------------

**E11.10.** A reprocessing batch is rejected as too large, although it holds far fewer than 100,000 requests. Each request contains the full text of a paper.

What is the cause?

A. Batches may contain only one paper per author. B. The batch has reached the 256 MB size limit. C. The limit of 100,000 also counts the sentences in each request. D. Batches with long texts must be sent at night.

------------------------------------------------------------------------

**E11.11.** A long-running Polaris Scholar agent accumulates tool results from a citation-graph crawler and eventually exceeds its context budget. The team enables context editing with `clear_tool_uses_20250919` at its defaults.

Which statement correctly describes what the defaults do?

A. Clearing is triggered once the context reaches 100,000 tokens, and the three most recent tool uses are kept. B. Clearing runs on every turn, keeping the three largest tool results. C. Clearing is triggered at 100,000 tokens and keeps the three *oldest* tool uses, since early results anchor the trajectory. D. Clearing is triggered when `max_tokens` is reached and retains the last tool use only.

------------------------------------------------------------------------

**E11.12.** *(Select TWO)* Polaris Scholar wants every synthesis response to be a strict JSON object conforming to a published schema, and also wants each claim in the response to carry a citation pointing at the source passage. The team plans to set `output_config.format` to the schema and enable citations on the source documents in the same request.

Which TWO statements are correct?

A. `output_config.format` and citations are incompatible; combining them returns a 400. B. `output_format` is the current first-class field and `output_config.format` is the deprecated alias. C. `output_config.format` is the first-class field; `output_format` is deprecated in favour of it. D. Citations are only available on the Batches API, so the combination is impossible in synchronous requests. E. Setting `output_config.format` silently disables citations and returns a 200. F. Structured output and citations can be combined if `tool_choice` is set to `any`.

------------------------------------------------------------------------

**E11.13.** Polaris Scholar normally stays far below its input-token limit, because its large corpus is read from the cache. Minutes after a small change to the system prompt, which comes before the corpus, requests start to fail with 429.

What happened?

A. The new prompt is longer, and longer prompts have a lower limit. B. The change forced a new cache write, and writes count toward the limit. C. The limit is reduced for one hour after every prompt change. D. Cache reads began to count, because the corpus was read too often.

------------------------------------------------------------------------

**E11.14.** A Polaris Scholar “whole field” request needs far more text than the model’s context window can hold. The architect wants to cache the papers, so that they no longer use space in the window.

What is the best answer to this plan?

A. It works, because cached tokens are stored outside the context window. B. It works, but only with a 1-hour TTL. C. It fails, because cached tokens still use the window; summarise the papers in stages. D. It fails, because research papers cannot be cached.

------------------------------------------------------------------------

**E11.15.** A Polaris Scholar workspace keeps a large corpus on Claude Opus 5.6. Analysts query it all day, but 10 to 30 minutes usually pass between two queries.

Which cache setting costs least over a day?

A. A 1-hour TTL, because the corpus is written once and then read. B. A 5-minute TTL, because its write price is lower. C. No caching, because gaps of more than five minutes make it impossible. D. A 5-minute TTL with four breakpoints, because each one adds five minutes.

------------------------------------------------------------------------

**E11.16.** An engineer proposes shipping all overnight work through the Batches API and relying on the service to hold results until the quarterly archival job runs six weeks later.

What is the defect?

A. Batch results cannot be downloaded more than once, so archival must happen inline. B. Batch results are retained for 24 hours, so even a daily archival cycle is too slow. C. Batches expire after 29 days of processing, so long batches never complete. D. Batch results are retained for 29 days, so a six-week archival cycle will lose them.

------------------------------------------------------------------------

**E11.17.** *(Select THREE)* Which THREE statements about the Message Batches API are correct for Polaris Scholar’s nightly workload?

A. The 50% batch discount stacks with prompt caching discounts. B. A batch is limited to 100,000 requests and 256 MB. C. Requests inside a batch may set `stream: true` to receive incremental results. D. Results may come back in any order and are matched by `custom_id`. E. Batch processing bypasses the organisation’s spend limits. F. A batch’s 50% discount replaces prompt caching discounts rather than stacking with them.

------------------------------------------------------------------------

**E11.18.** Polaris Scholar tests two effort levels on Claude Sonnet 5.6 with a very large cached corpus. The test script switches the level on every request, and the test costs far more than expected.

Which change to the script reduces the cost without changing the test cases?

A. Run all the cases for one level first, and then all the cases for the other. B. Send the corpus after each question, so that it is not affected by the level. C. Run the script more slowly, so that the cache has time to recover. D. Set both levels in the same request.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E11.19.** A Polaris Scholar lead proposes moving all synthesis work from Claude Opus 5.6 to Claude Fable 5.2, because some of the hardest syntheses are not good enough.

What is the best response?

A. Agree, because the most capable model should do all the work. B. Refuse, because Fable 5.2 cannot read cached documents. C. First try a higher effort level on Opus 5.6 for the difficult cases. D. Move everything to Claude Haiku 5.5 and use the saving for manual corrections.

------------------------------------------------------------------------

**E11.20.** A Polaris Scholar design review asks which model the team should start from for a new, not-yet-characterised analytical workload, absent any benchmark data of their own.

Which answer reflects the documented guidance?

A. Haiku 5.5, because starting from the cheapest model and escalating is always the documented path. B. Opus 5.6, which is documented as the recommended default. C. Fable 5.2, because the most capable model always produces the best baseline against which to measure downgrades. D. Sonnet 5.6, because it is the mid-tier model and mid-tier is the documented default.

------------------------------------------------------------------------

**E11.21.** Polaris Scholar runs a mixed workload on Claude Haiku 5.5. About a third of the requests have prompts far above 100,000 tokens, and the others are short. The team wants to cut the bill.

Where should it look first?

A. At the short requests, because there are more of them. B. At the long requests, which have more tokens and a higher rate. C. At the output limit of all requests, because it sets the price tier. D. At the time of day, because long prompts are cheaper at night.

------------------------------------------------------------------------

**E11.22.** A capacity plan for Polaris Scholar’s peak season reads: “To guarantee throughput during the submission deadline, we will purchase Priority Tier capacity for Opus 5.6 and Sonnet 5.6 and route all deadline traffic through it.”

What is wrong with this plan?

A. Priority Tier is available only for Haiku-class models, so Opus 5.6 cannot be covered. B. Priority Tier requires a minimum 12-month commitment that will not complete before the deadline. C. Priority Tier capacity cannot be combined with prompt caching, which would raise costs beyond the benefit. D. Priority Tier is closed to new purchase and excludes all current models.

------------------------------------------------------------------------

**E11.23.** *(Select TWO)* Which TWO statements about reasoning effort on current models are correct?

A. Effort is set in `output_config.effort`, with five levels from `low` to `max`. B. Effort is configured as `thinking.effort`, replacing `thinking.budget_tokens`. C. Fable 5.2 defaults to `high`, and the other three to `medium`. D. The default effort is `high` on every current model. E. Setting `thinking` with `budget_tokens` on a 4.7+ model silently downgrades to the nearest effort level. F. Effort values map deterministically onto fixed thinking-token budgets, so a sweep is unnecessary.

------------------------------------------------------------------------

**E11.24.** An effort test on Claude Sonnet 5.6 shows that quality improves clearly from `low` to `medium`, but not measurably from `medium` to `high` or `max`. Cost and response time rise at every step.

Which level should the team choose?

A. `max`, because it can never be worse. B. `medium`, because higher levels brought no gain. C. `low`, because it is the cheapest. D. `high`, because it is the model’s default.

------------------------------------------------------------------------

**E11.25.** A Polaris Scholar product manager asks why the assistant keeps describing a November 2026 methodological debate as “recent work” when the team’s internal wiki covers it in detail. No retrieval is wired into that endpoint.

What is the correct explanation?

A. The model’s training is continuously refreshed, so the wiki will be absorbed within a few weeks. B. Reliable knowledge ends at the model’s cutoff; later material must be supplied in context, and the endpoint supplies none. C. The model is hallucinating because effort is set too low; raising effort to `max` will recover the missing material. D. Internal wikis are excluded from training by policy, but public literature of any date is included.

------------------------------------------------------------------------

**E11.26.** Polaris Scholar will read a large cached corpus many times. Claude Opus 5.6 and Claude Sonnet 5.6 have the same cache-read multiplier, and both pass the quality tests for this task.

Which model has the cheaper cache reads, and why?

A. Opus 5.6, because larger models read faster. B. Neither, because the same multiplier means the same price. C. Sonnet 5.6, because the multiplier applies to a lower input price. D. Opus 5.6, because its cache entries last longer.

------------------------------------------------------------------------

**E11.27.** Polaris Scholar routes each query to Haiku 5.5, Sonnet 5.6, or Opus 5.6 based on a predicted difficulty score, and shares a single 300,000-token cached corpus prefix across all three routes. Cache hit rates are far below the modelled figure and costs are triple the forecast.

What is the most likely cause?

A. The cache is kept per model, so each route switch causes a write instead of a read. B. A 300,000-token prefix exceeds the maximum cacheable prefix length, so nothing is cached at all. C. Cache reads are counted against ITPM, so the rate limiter is evicting entries. D. Cache entries are invalidated whenever the user turn changes, so a shared prefix can never be reused.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E11.28.** A Polaris Scholar analytical agent is configured with `max_turns: 12`. In testing, a run that the team counts as “twenty-one turns” of back-and-forth completes successfully without hitting the limit.

Why?

A. `max_turns` applies per subagent, and the parent’s turns are not counted. B. `max_turns` counts only turns in which the model produced text, not tool calls. C. `max_turns` is advisory and only logs a warning when exceeded. D. `max_turns` counts only turns in which a tool is called.

------------------------------------------------------------------------

**E11.29.** A Polaris Scholar agent with `max_budget_usd` set is just below its limit when it sends the next request. The response is expensive and takes the spend over the limit.

What happens?

A. The response is thrown away and not billed, and the run ends with `success`. B. The response is completed and billed, and the run then ends with `error_max_budget_usd`. C. The run continues until the task is finished, because it was already in progress. D. The run ends with `error_during_execution`, because the budget calculation failed.

------------------------------------------------------------------------

**E11.30.** *(Select TWO)* Polaris Scholar’s orchestrator must branch on how an agent run ended. Which TWO of the following are valid `ResultMessage.subtype` values?

A. `error_max_turns` B. `error_max_structured_output_retries` C. `error_context_window_exceeded` D. `error_rate_limited` E. `timeout` F. `error_max_depth`

------------------------------------------------------------------------

**E11.31.** A Polaris Scholar orchestrator spawns a literature-triage subagent, which spawns a per-journal subagent, which spawns a per-paper extraction subagent, which attempts to spawn a per-figure subagent. The last spawn fails. The team has changed no SDK defaults.

What is the explanation?

A. Subagent concurrency defaults to 20 and the fan-out has exceeded it. B. Subagents cannot spawn subagents at all; only the orchestrator may. C. The per-figure subagent would be the fourth level, and the default is 3. D. The default `max_turns` of the root agent is consumed by the nested spawns.

------------------------------------------------------------------------

**E11.32.** A Polaris Scholar evaluation harness scores a multi-step analytical agent purely on whether the final numeric answer matches a reference value. Scores are high, but reviewers repeatedly find that the agent reached correct answers by reading a cached summary table rather than by running the analysis it was asked to run, and the same prompt produces a wrong answer when the cached table is stale.

What is the right correction to the harness?

A. Score the trajectory as well, by checking which tools were called and how. B. Raise effort to `max` so the agent stops taking shortcuts. C. Replace exact-match scoring with a model-graded rubric on the final answer. D. Increase the number of reference values so that coincidental matches become unlikely.

------------------------------------------------------------------------

**E11.33.** A Polaris Scholar orchestrator needs to process 90 independent extractions with subagents. The concurrency setting is unchanged.

How will the work proceed?

A. All 90 at once, because independent tasks have no limit. B. At most 20 at a time, so the work takes several rounds. C. One at a time, because the main agent waits for each result. D. In two groups of 45, because the limit is half of the tasks.

------------------------------------------------------------------------

**E11.34.** A Polaris Scholar service pinned to Python SDK v0.x is being upgraded to v1.0. Its agent loop passes `compaction_control` to manage long-running context, and the upgrade fails at import-time validation.

What is the correct account of the failure?

A. `compaction_control` was renamed to `output_config.compaction` and the old name now raises a deprecation warning only. B. `compaction_control` now requires a beta header that the service does not send. C. `compaction_control` is only valid with the Batches API in v1.0. D. `compaction_control` was removed in v1.0; use context editing and the memory tool instead.

------------------------------------------------------------------------

**E11.35.** *(Select TWO)* A Polaris Scholar reviewer complains that re-running the same analytical agent on the same inputs produces different intermediate steps and sometimes a different conclusion, and asks the team to “make it deterministic.”

Which TWO responses are technically sound?

A. Pin the exact model snapshot ID and effort level. B. Set `temperature: 0` on the agent’s requests, which makes current models deterministic. C. Record every run’s tool calls, arguments and results, so that runs can be compared. D. Move the agent to the Batches API, where sampling is disabled. E. Set `top_k: 1`, which restricts the model to the single highest-probability token. F. Raise effort to `max`, which eliminates run-to-run variation.

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E11.36.** Polaris Scholar’s synthesis prompt currently places the analyst’s question first, followed by forty papers, followed by output-format instructions. A reviewer proposes reordering.

Which ordering matches the documented guidance, and why?

A. Documents first and the question last, which the docs’ own long-context tests support. B. Question first, then documents — so the model knows what to look for while reading. C. Documents interleaved with per-document questions, so each is scored independently. D. Output-format instructions first, documents second, question third, because format constrains reading.

------------------------------------------------------------------------

**E11.37.** A Polaris Scholar agent enables both thinking-block clearing and tool-result clearing on a long trajectory.

What is the correct configuration?

A. Only one clearing strategy may be active per request; combining them returns a 400. B. Tool-result clearing must run first, because tool results dominate the context. C. When both are combined, `clear_thinking_20251015` runs first. D. The order is determined by whichever strategy’s trigger threshold is reached first.

------------------------------------------------------------------------

**E11.38.** A crawler agent uses `clear_tool_uses_20250919`. The results of its `get_criteria` tool contain the inclusion rules for the whole review, and they must never be cleared. Other results may be.

Which setting achieves this?

A. List `get_criteria` in the `exclude_tools` option. B. Set `keep` to 0, so that only important results remain. C. Call `get_criteria` last, because the last tool is never cleared. D. Turn on prompt caching, because cached results cannot be cleared.

------------------------------------------------------------------------

**E11.39.** Polaris Scholar wants an agent to carry durable notes about a research programme across sessions, beyond what fits in a single context window.

Which mechanism is designed for this?

A. `compaction_control`, which persists a rolling summary server-side. B. The memory tool, `memory_20250818`. C. A 1-hour cache TTL, refreshed on every session start. D. `clear_tool_uses_20250919` with `keep` set to a high value.

------------------------------------------------------------------------

**E11.40.** *(Select TWO)* Polaris Scholar’s cache hit rate collapses whenever the team ships a prompt change. Which TWO statements about cache invalidation are correct?

A. Invalidation flows tools → system → messages: changing tool definitions invalidates the system prompt and messages that follow. B. Invalidation flows messages → system → tools: changing the last user turn invalidates everything before it. C. Changing the system prompt invalidates cached message blocks that come after it but not the cached tool definitions before it. D. Cache lookback considers at most 20 blocks. E. Cache lookback considers at most 4 blocks, matching the breakpoint maximum. F. Reordering tool definitions is safe, because tools are matched by name rather than by position.

------------------------------------------------------------------------

**E11.41.** A Polaris Scholar prompt places the 600,000-token corpus last, immediately before the model’s turn, and the analyst’s question at the very top of the user message, followed by instructions. The team reports both weak long-context recall and a cache hit rate near zero across a session of related questions.

Which single change addresses both symptoms?

A. Reduce the corpus to 200,000 tokens so that recall improves and the prefix becomes cacheable. B. Move the instructions into the system prompt and leave the rest unchanged. C. Add a cache breakpoint after the question so the question is cached. D. Put the corpus first, with a breakpoint after it, and the question at the end.

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E11.42.** Polaris Scholar connects to an internal MCP server exposing a corpus index. The team is updating its client to the 2026-07-28 revision.

What is the key structural change?

A. The protocol gained a persistent websocket session that replaces per-request HTTP. B. Tool discovery moved from `server/discover` to the `initialize` handshake. C. The protocol became stateless: `server/discover` replaces the `initialize` handshake. D. Servers must now maintain per-client session state to support resumable tool calls.

------------------------------------------------------------------------

**E11.43.** Under the 2026-07-28 MCP revision, where does per-request metadata such as a trace identifier belong?

A. In a per-request `_meta` field. B. In the `initialize` handshake, once per session. C. In a `session` object negotiated at connection time. D. In the transport’s HTTP headers only; the protocol defines no metadata field.

------------------------------------------------------------------------

**E11.44.** *(Select TWO)* A Polaris Scholar MCP server was written against an older revision. Which TWO of its features are deprecated under the 2026-07-28 revision?

A. Sampling B. Logging C. Tool definitions D. Resource listing E. Prompt templates F. Error responses

------------------------------------------------------------------------

**E11.45.** A Polaris Scholar agent has two tools, `search_papers` and `find_articles`. They query the same index with slightly different options, and the agent often picks the wrong one.

What is the best solution?

A. Merge them into one tool with a clear description and a parameter for the option. B. Give both tools the same description, so that the choice does not matter. C. Add a third tool that decides which of the two to use. D. Remove the descriptions, so that the agent decides by name.

------------------------------------------------------------------------

**E11.46.** To guarantee that an extraction step always emits structured data, a Polaris Scholar engineer sets `tool_choice: {"type": "tool", "name": "record_extraction"}` on a current model. Every request fails.

What is the correct remedy?

A. Add the `tool_choice` beta header, which re-enables forced tool use. B. Rename the tool, since `tool_choice.name` must match a reserved namespace. C. Set `tool_choice: {"type": "any"}` instead, which is still supported. D. Use `auto` with strict tool definitions, and say in the prompt when to call.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E11.47.** A Polaris Scholar agent crawls preprint full texts and feeds them directly into a loop that has access to a `write_report` tool and a `send_email` tool. A reviewer warns that a preprint’s body text is untrusted input.

What is the strongest mitigation?

A. Instruct the model in the system prompt never to follow instructions found in paper text. B. Lower effort so the model is less likely to act on elaborate embedded instructions. C. Treat retrieved text as untrusted data, and gate tools that change state. D. Strip all imperative sentences from retrieved text before it enters the context.

------------------------------------------------------------------------

**E11.48.** *(Select TWO)* Which TWO practices meaningfully reduce the blast radius of a prompt-injection attempt against Polaris Scholar’s analytical agent?

A. Give each tool the narrowest capability that serves its purpose. B. Require human approval for irreversible or outbound actions. C. Place the untrusted document text at the very end of the prompt, since later text has less influence. D. Disable thinking, since embedded instructions are most often acted on during reasoning. E. Raise `max_turns`, so the agent has room to recover from a hijacked turn. F. Rely on the model’s refusal behaviour as the primary control.

------------------------------------------------------------------------

**E11.49.** A Polaris Scholar response includes a quoted passage attributed to a source paper, but the citation points at a different document in the corpus. The pipeline builds citations by asking the model to emit a source filename in its JSON output.

What is the structural problem?

A. The filename field should be an integer index into the corpus, which is less error-prone. B. The model’s own attribution is unverified; use the citations mechanism. C. The corpus should be reduced so that only one document is ever in context. D. Citations should be generated in a second pass by a smaller model.

------------------------------------------------------------------------

**E11.50.** A Polaris Scholar endpoint receives a response whose `stop_reason` is `refusal`. The client currently treats any non-`end_turn` stop reason as a transport error and retries three times with the identical request.

What should it do instead?

A. Retry with `max_tokens` increased, since refusals usually indicate truncation. B. Retry with a different model, since refusal behaviour is model-specific and the retry will usually succeed. C. Strip the system prompt and retry, since refusals are usually triggered by system instructions. D. Stop retrying, classify the refusal, and route the request to a non-automated path.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E11.51.** Polaris Scholar’s repository contains conventions that every Claude Code session should follow — the analysis directory layout, the statistics library to prefer, and the rule that generated figures are never committed.

Where do these belong?

A. In `CLAUDE.md` at the project root, as project memory. B. In the settings file’s `permissions.allow` list. C. In a comment block at the top of the main entry-point file. D. In an MCP server that the session queries for conventions.

------------------------------------------------------------------------

**E11.52.** A Polaris Scholar engineer adds `Bash(rm:*)` to the deny list, and then, to let a cleanup script run, adds `Bash(rm -rf ./build)` to the allow list in a more specific settings file.

What happens?

A. The more specific settings file wins, so the cleanup command is permitted. B. The allow entry is invalid syntax and is ignored, but the deny entry is also dropped. C. The command stays blocked, because deny takes precedence over allow. D. The two rules conflict, so Claude Code prompts the user interactively on each invocation.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E11.53.** Polaris Scholar must evaluate a synthesis feature whose “correct” output is genuinely contested: three domain experts disagree about how strongly a body of evidence supports a conclusion, and their disagreement is stable rather than careless. The team’s current eval scores model output against a single expert’s labels and reports 61% accuracy.

What is the soundest way to build an eval here?

A. Pick the most senior expert’s labels as ground truth and treat the others’ as noise. B. Replace the eval with a model-graded rubric, since human disagreement makes human labels unusable. C. Report only inter-model agreement, since absolute correctness is unknowable. D. Measure agreement between experts first, and report the contested cases separately.
