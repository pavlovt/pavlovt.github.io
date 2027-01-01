# Exam 5 — Regulated and High-Assurance Systems

**Instructions.** 53 questions, 120 minutes, closed book. Single-answer questions have four options; multiple-response questions are marked “(Select TWO)” or “(Select THREE)” and are scored all-or-nothing. Answers and worked explanations are in the back of the volume.

Every scenario in this exam is set in financial-services or healthcare engineering. Audit, residency, retention, PII-handling and approval requirements appear in the stems as *given system requirements*: your task is to engineer against them, not to evaluate them.

> **This is the hardest tier in this book.** Exams 5 and 6 are deliberately calibrated above the real exam. A score here is a diagnostic of depth, not a predicted exam result — do not read it as one.

## Section 1 — Applications and Integration

**E5.1.** A claims-adjudication service must keep inference in the United States, so every request sets `inference_geo: "us"`. The service also relies heavily on prompt caching.

How does the setting affect the price?

-   **A.** It has no effect, because data residency is free on current models.
-   **B.** It raises the price of output tokens only.
-   **C.** It applies a 1.1x multiplier to every token category, cached tokens included.
-   **D.** It removes the cache discount, because cached data cannot stay in one region.

**E5.2.** A bank’s platform team must attribute Claude spend to the five business units that use a shared internal gateway. Their design sets `metadata.user_id` to a string of the form `bu-<unit>-<employee-hash>` on every request, and a nightly job pulls the Usage and Cost API grouped by that field to produce the chargeback report. The report comes back empty.

Which statement identifies the defect?

-   **A.** The Usage and Cost API does not group by `metadata.user_id`; per-unit costs need separate API keys or workspaces.
-   **B.** `metadata.user_id` is capped at 512 characters, and the composite string will be truncated for some units.
-   **C.** The Messages API has no idempotency key, so a retried request can be counted twice in any spend attribution scheme.
-   **D.** Cache reads are billed at a reduced multiplier, so a chargeback report that sums raw token counts will overstate the cost of cache-heavy units.

**E5.3.** A de-identification step on Claude Haiku 5.5 reads a long cached policy block and adds one patient record. Requests with short records are cheap, but requests with long records cost several times more, because their prompts pass 100,000 tokens.

Which change lowers the cost without changing the model?

-   **A.** Move the patient record in front of the policy block, so that it is cached too.
-   **B.** Set a 1-hour TTL, because long-lived entries are exempt from the threshold.
-   **C.** Raise the effort level, so that long records need only one attempt.
-   **D.** Split long records, so that each request stays under the threshold.

**E5.4.** (Select TWO) A payments team is building an Agent SDK workflow in which any transfer above a threshold must be approved by a named reviewer before it executes. Which two statements about implementing that gate are correct?

-   **A.** A `canUseTool` callback that returns `permissionDecision: "defer"` ends the turn, so the call can wait for the reviewer.
-   **B.** A bare `allowedTools` entry or `bypassPermissions` skips `canUseTool`, so a check that must always run belongs in a `PreToolUse` hook.
-   **C.** Setting `permissionMode: "dontAsk"` defers calls that would otherwise prompt, which is the recommended way to queue them for review.
-   **D.** A `PreToolUse` hook that returns `allow` short-circuits the deny and ask rules, so the reviewer’s approval can be expressed as a hook allow.
-   **E.** `max_turns` bounds the number of tool calls an agent can make, so setting it to 1 is equivalent to requiring approval for each call.

**E5.5.** A clinical-coding endpoint is built like this: tool definitions carry `strict: true`; `output_config.format` supplies a JSON schema whose every property is required and whose `additionalProperties` is `false`; `enum` values list the permitted diagnosis codes for the encounter; and citations are enabled so each extracted code can be traced to a line in the chart. The request returns HTTP 400.

What causes the 400?

-   **A.** Placing clinical values in `enum` entries is disallowed, because the compiled schema is cached outside the message-content retention protections.
-   **B.** Citations cannot be combined with `output_config.format`; enabling both returns 400.
-   **C.** The schema exceeds the limit on optional parameters across all strict and JSON schemas.
-   **D.** `strict: true` on tool definitions cannot be combined with `output_config.format` in the same request.

**E5.6.** An overnight job reclassifies documents through the Message Batches API. Every request carries the same retention rubric behind a cache breakpoint. The run usually lasts well over an hour.

Which statement about this setup is correct?

-   **A.** Caching has no effect in a batch, so the rubric should be shortened instead.
-   **B.** The batch discount replaces the cache discount, so only one of them applies.
-   **C.** The two discounts combine, and the 1-hour TTL gives more cache hits.
-   **D.** The rubric must be sent in a separate request before each document.

**E5.7.** A brokerage wraps every Claude call in a retry helper: on HTTP 429 it sleeps with exponential backoff and retries up to eight times, logging a warning each time. During the last week of a month the trading-surveillance service goes dark for six hours; every request fails after eight attempts and the log is full of identical warnings.

What is wrong with the design?

-   **A.** This 429 comes from the monthly spend cap and is never retryable; the helper must detect its error code and fail fast.
-   **B.** HTTP 529 `overloaded_error` indicates capacity rather than a rate limit, and the helper does not distinguish it from 429.
-   **C.** The SDK already retries 429 twice by default, so the helper’s eight attempts multiply into sixteen.
-   **D.** The `retry-after` header is expressed in seconds, and exponential backoff that ignores it will retry earlier than permitted and fail again.

**E5.8.** A claims intake pipeline sends scanned forms to Claude at the scanner’s full resolution. The team wants to lower the image cost but must not lose accuracy on small printed fields.

What is the safest method?

-   **A.** Reduce every page to a thumbnail, because Claude restores missing detail.
-   **B.** Keep full resolution, because image size does not affect the cost.
-   **C.** Send only the first page of each claim.
-   **D.** Lower the resolution step by step and stop before the extraction tests fail.

**E5.9.** An audit-report generator on `claude-opus-5-6` streams a narrative of roughly 90,000 output tokens. The connection drops partway through. The recovery path re-sends the original request with an assistant turn prefilled with the text received so far, so the model “continues where it left off”. Every recovery attempt returns HTTP 400.

What is wrong?

-   **A.** The report exceeds the model’s maximum output, so the generation cannot complete regardless of recovery strategy.
-   **B.** Prefill returns 400 on this model; an interrupted generation is resumed with a user message instead.
-   **C.** Tool-use and thinking blocks are not partially recoverable, so a break inside one of them invalidates the recovery.
-   **D.** Non-streaming requests are subject to a 10-minute ceiling, which a generation of this length will exceed.

**E5.10.** A dispute-resolution service posts each Claude-produced summary to an immutable ledger. To protect against double-posting when a request times out and the client retries, the design sends an `Idempotency-Key` header on the Messages API request and treats a repeated key as proof the model was called only once.

What is wrong?

-   **A.** The API has no idempotency key; the application must record a request ID and check it itself.
-   **B.** The key must be a UUID, and a non-UUID value is silently ignored.
-   **C.** Idempotency applies only to the Message Batches API, where `custom_id` fills that role.
-   **D.** The header works, but it does not cover streaming requests, which is the case that actually times out.

**E5.11.** (Select THREE) A team is investigating why a long-lived cached prefix on a prior-authorisation service misses intermittently. Which three statements are correct?

-   **A.** Sending `diagnostics.previous_message_id` asks the API to compare the request with that earlier message.
-   **B.** `cache_miss_reason` can name the level that changed, for example `tools_changed` or `system_changed`.
-   **C.** A change to the tool definitions invalidates the system and message caches as well.
-   **D.** `cache_read_input_tokens` of 0 establishes that the prefix was shorter than the model’s minimum cacheable length.
-   **E.** The diagnostics response reports the index of the first content block at which the two prefixes diverged.
-   **F.** A `cache_miss_reason` of `unavailable` means the entry’s TTL elapsed before the request arrived.

**E5.12.** A trading-surveillance service reads a very long cached prefix on each request, writes a small amount to the cache and sends a short uncached question.

Which of these tokens count toward the input-tokens-per-minute limit?

-   **A.** All of them, because the limit covers the whole prompt.
-   **B.** Only the cached prefix, because it is the largest part.
-   **C.** The cache writes and the uncached input, but not the cache reads.
-   **D.** Only the uncached input, because all cache traffic is excluded.

**E5.13.** A nightly PII-redaction job submits 48,000 records to the Message Batches API. The loader builds a list of records, submits them in that order, then streams the results file and writes result *i* back to record *i* of the list. Spot checks show redacted text attached to the wrong patients.

What is wrong?

-   **A.** Batch results are available for 29 days from creation, and the loader reads them too late.
-   **B.** Batch results can arrive in any order; `custom_id` is the only join key, and the positional write is unsound.
-   **C.** Batch usage is billed at 50% of standard prices, so the cost model, not the correctness, is what the loader has wrong.
-   **D.** Requests that expire after 24 hours are not billed, so the result file is shorter than the input list.

**E5.14.** A wealth-advisory console uses Claude Opus 5.5 with `speed: "fast"`, `inference_geo: "us"` and prompt caching on the same request.

How is such a request priced?

-   **A.** The three settings cannot be combined, so the request is rejected.
-   **B.** Only the most expensive of the three settings affects the price.
-   **C.** Fast mode replaces caching, so all input is billed at the fast input price.
-   **D.** The settings stack, with the other multipliers applied to fast-mode prices.

**E5.15.** A suitability-review service must attach a disclosure record to every advisory interaction. To guarantee the model always emits one, the design sets `tool_choice: {"type": "tool", "name": "file_disclosure"}` on every request to `claude-opus-5-6`. Every request returns HTTP 400.

What is wrong?

-   **A.** Forced `tool_choice` returns 400 on current models; use `output_config.format` for a guaranteed shape.
-   **B.** Forced `tool_choice` raises the injected tool-use system prompt from 286 to 406 tokens, which pushes the prefix past a limit.
-   **C.** A tool used under `strict: true` counts against the limit of 256 strict tools per request.
-   **D.** Changing `tool_choice` between requests invalidates the message-level cache, so a workflow that varies it rewrites its history on each change.

**E5.16.** A health insurer runs two workloads through one workspace. One must execute inference only on US-based infrastructure and sets `inference_geo: "us"`; the other has no such requirement and omits the parameter. The auditors ask for a monthly report that demonstrates the first workload’s inference actually ran under the restriction.

Which Usage and Cost API grouping dimension answers the question?

-   **A.** api key
-   **B.** `speed`
-   **C.** `inference_geo`
-   **D.** context window

**E5.17.** (Select TWO) A validated clinical-decision-support workflow must not change model behaviour without a revalidation cycle. The configuration pins `model: "claude-opus-5-6"`. Which two statements are correct?

-   **A.** Dateless IDs on 4.6 and later are fixed snapshots rather than moving aliases, so this configuration already pins the weights.
-   **B.** Revalidation must fit inside the deprecation notice, which is at least 60 days.
-   **C.** A dateless ID on current models resolves to the newest snapshot in its line, so a date suffix must be appended to pin the configuration.
-   **D.** A Priority Tier commitment keeps a deprecated model available past its retirement date for committed customers.
-   **E.** Because the pin is stable, no migration plan is required; the configuration can be left unchanged indefinitely.

**E5.18.** To satisfy an audit requirement that every automated clinical determination be reconstructable, a team logs the full JSON request body and the full response body — including thinking blocks — into the organization’s general-purpose searchable log index, which is readable by the whole support organization.

What is the principal defect?

-   **A.** Thinking blocks are preserved by default on current models, so logging them duplicates content the API already retains.
-   **B.** The log store now holds the same patient data as the prompt, but far more people can read it.
-   **C.** Full-body logs grow faster than the retention schedule permits, so the index will exceed its storage budget.
-   **D.** Zero-data-retention processing means the API keeps no copy, so the log is the only record and must therefore be complete.

## Section 2 — Model Selection and Optimization

**E5.19.** A team must choose a model for an eligibility-determination step whose decisions are audited.

What should it do first?

-   **A.** Pick the model with the largest context window, because member histories are long.
-   **B.** Pick the cheapest model and wait for complaints.
-   **C.** Pick the model with the most recent release date.
-   **D.** Build a labelled test set from past determinations and compare the models on it.

**E5.20.** A triage service holds a multi-request conversation per case. It sends the first turn at the model default effort and, when a rules engine flags the case as complex, sets `output_config.effort: "high"` on the next turn in the same thread. Cache hit rate collapses on flagged cases.

What explains it, and what is the remedy?

-   **A.** `output_config.effort` on `claude-opus-5-6` defaults to `medium`, so the first turn was already below `high`.
-   **B.** Changing effort between requests restarts the prompt cache; a beta feature can preserve it across the change.
-   **C.** Effort belongs in `output_config`, not inside `thinking`; a `thinking` block carrying `budget_tokens` returns 400 on 4.7 and later.
-   **D.** Setting effort explicitly to the model’s own default does not invalidate the cache, so only non-default values matter.

**E5.21.** (Select TWO) Which two statements about sampling and reasoning controls on current models are correct?

-   **A.** `temperature`, `top_p` and `top_k` return 400 on 4.7 and later models.
-   **B.** `budget_tokens` returns 400 on 4.7 and later; `output_config.effort` sets the reasoning depth.
-   **C.** `output_config.effort` accepts only `low`, `medium` and `high`.
-   **D.** `temperature: 0` remains accepted on current models as the documented way to obtain deterministic output for regulated workflows.
-   **E.** The default effort on `claude-opus-5-6` is `high`.

**E5.22.** A nightly batch sets `inference_geo: "us"` on every request. Most requests succeed, but the subset routed to a pinned `claude-opus-4-5` snapshot used by a legacy validated workflow returns HTTP 400.

What is the cause?

-   **A.** `inference_geo` is supported on 4.6 and later models and returns 400 on earlier ones, including the pinned Opus 4.5 snapshot.
-   **B.** `inference_geo` cannot be set per request inside a batch; it must be set once on the batch.
-   **C.** The workspace’s `allowed_inference_geos` excludes `us`, which fails only for models that enforce it.
-   **D.** `inference_geo: "us"` is a 1.1x price modifier and is rejected when it would carry the request past the workspace spend limit.

**E5.23.** A loan-underwriting desk sends a long rulebook as a cached prefix. Work arrives in short bursts about every 20 minutes. The usage report shows a new cache write at the start of every burst.

Which change reduces the number of writes?

-   **A.** Move the rulebook to the end of the prompt.
-   **B.** Send the bursts through a different API key each time.
-   **C.** Set `ttl: "1h"`, so that the entry lasts until the next burst.
-   **D.** Add a second breakpoint with the default TTL to the same rulebook.

**E5.24.** A design document for a new claims-decision path states: “To meet the 2-second p99 commitment we will purchase Priority Tier capacity for `claude-opus-5-6` and run the interactive path on it, falling back to standard service tier only on overflow.”

What must the reviewer say?

-   **A.** Fast mode cannot be combined with a Priority Tier commitment, so the latency plan and the capacity plan conflict.
-   **B.** Priority Tier responses carry `anthropic-priority-*-tokens-*` headers, which the fallback logic must read to detect overflow.
-   **C.** Each token consumed with `inference_geo: "us"` draws down 1.1 tokens of committed throughput, which the capacity sizing omits.
-   **D.** Priority Tier is closed to new purchase and excludes all current models, so the plan must be replaced.

**E5.25.** A transaction-categorisation step on `claude-opus-5-5` sends a 1,100-token prompt and produces about 100 tokens of final answer per request, but is billed for several times that many output tokens. The team’s eval shows no accuracy difference between `low` effort and the model default. The workload is interactive and the prompt is distinct on every request.

Which single change cuts cost the most without changing the model?

-   **A.** Enable `speed: "fast"`, which raises output tokens per second.
-   **B.** Set `output_config.effort: "low"`, to reduce billed reasoning.
-   **C.** Move the 1,100-token prompt behind a `ttl: "1h"` cache breakpoint.
-   **D.** Move the workload to the Message Batches API for the 50% discount.

**E5.26.** (Select THREE) A health system is budgeting a `claude-haiku-5-5` workload whose prompt length varies. Which three statements are correct?

-   **A.** Haiku 5.5 is the only current model whose price depends on the prompt length.
-   **B.** The 100,000-token threshold counts cache read and cache write tokens as well as uncached input.
-   **C.** The tier is decided per request, so a mixed workload pays both rates on the same day.
-   **D.** Above the threshold the 5x multiplier applies to input tokens only; output stays at the base rate.
-   **E.** The threshold is evaluated on the `input_tokens` field alone, so a large cached prefix never triggers it.
-   **F.** Submitting the long-prompt share through the Message Batches API avoids the long-context rate.

**E5.27.** A regulatory-research assistant reads a very large cached corpus. An engineer argues that Claude Fable 5.2 must have the cheapest cache reads, because its read multiplier is lower than that of Claude Sonnet 5.6.

What is wrong with the argument?

-   **A.** The multiplier applies to each model’s own input price, and Fable’s is much higher.
-   **B.** Fable 5.2 does not support prompt caching.
-   **C.** Cache reads cost the same on every model.
-   **D.** The multiplier applies to output tokens, not to cache reads.

## Section 3 — Agents and Workflows

**E5.28.** An Agent SDK workflow that files regulatory reports sets `max_budget_usd: 2.00`. The design document records this as a hard guarantee that no single filing run can cost more than \$2.00, and the finance control that was going to sit in front of the service is removed on that basis.

What is wrong?

-   **A.** `max_turns` counts tool-use turns only, so the budget can be exhausted by a single long text turn that `max_turns` does not bound.
-   **B.** Default subagent concurrency is 20, so a fan-out multiplies the budget by the number of concurrent children.
-   **C.** The budget is checked after a response arrives, so one expensive turn can pass it; it is not a hard ceiling.
-   **D.** `max_budget_usd` applies per session, and a filing run that spans sessions is not covered by one value.

**E5.29.** An Agent SDK workflow must, for one submission: read three evidence files, run a validator once per file, and write a single summary. The agent issues the three reads as three parallel `tool_use` blocks in one assistant turn. Each validator call needs the preceding validator’s output, so the three validator calls are sequential. The write is one call. The run ends with a text-only assistant message containing the summary.

How many tool-use turns does the run take, and is `max_turns: 5` sufficient?

-   **A.** 7 tool-use turns; `max_turns` must be at least 7.
-   **B.** 6 tool-use turns, because the closing text message counts as a turn.
-   **C.** 5 tool-use turns, but `max_turns: 5` will be exceeded because the closing assistant message counts as a turn.
-   **D.** 5 tool-use turns; `max_turns: 5` is exactly sufficient, because the closing text-only turn is not counted.

**E5.30.** (Select TWO) A pharmacy agent may propose a drug-interaction override but the override must be enforced by the application, never by the model’s cooperation. Which two controls enforce that in code?

-   **A.** A `PreToolUse` hook, which runs before every other permission step and whose deny applies even in `bypassPermissions` mode.
-   **B.** A scoped deny rule, which blocks matching calls in every permission mode.
-   **C.** A system-prompt instruction that the agent must always ask a pharmacist before applying an override.
-   **D.** Listing only safe tools in `allowed_tools` while running the session in `bypassPermissions` mode.
-   **E.** Running the session in `acceptEdits` mode, which auto-approves only file operations and therefore leaves the override gated.

**E5.31.** A multi-jurisdiction review orchestrator is built as four nested levels: a top-level coordinator spawns one subagent per jurisdiction, each of which spawns one per product line, each of which spawns one per rule family. The deepest level never runs and the parent reports a refusal.

What is wrong?

-   **A.** Default subagent concurrency is 20, and the fan-out exceeds it at the third level.
-   **B.** The default subagent depth is 3, so the fourth level is refused.
-   **C.** Subagents inherit the parent’s permission mode, and the deepest level inherits a mode that denies its tools.
-   **D.** Each subagent has its own context window, so the deepest level receives no instructions from the coordinator.

**E5.32.** A compliance-monitoring agent runs headless and unattended against a fixed set of read-only tools. No human is available to answer a prompt. The team wants any call outside the sanctioned set to fail loudly rather than depend on the absence of a callback.

Which configuration expresses that?

-   **A.** `allowedTools` with the sanctioned tools, together with `permissionMode: "dontAsk"`.
-   **B.** `permissionMode: "plan"`, so the agent explores read-only and never edits.
-   **C.** `permissionMode: "default"` with no `canUseTool` callback, so unresolved calls fall through and are dropped.
-   **D.** `permissionMode: "bypassPermissions"` with `allowedTools` listing the sanctioned tools, so only those are approved.

**E5.33.** An orchestrator runs in `bypassPermissions` so it can operate on the build host unattended. One of its subagents processes third-party submissions, so its `AgentDefinition` sets `permissionMode: "default"` to sandbox it. Review finds the subagent running unrestricted.

What is wrong?

-   **A.** Deny rules are evaluated before the permission mode and therefore still apply in `bypassPermissions`, so the sandbox should have used deny rules — but the subagent’s mode was applied correctly.
-   **B.** Hooks still execute in `bypassPermissions` mode, so the subagent’s mode is irrelevant and a hook was required.
-   **C.** A subagent runs in `bypassPermissions` whenever the parent session does; a per-subagent `permissionMode` is applied only when the parent is in `default`, `dontAsk` or `plan`, so the sandboxing never took effect.
-   **D.** `bypassPermissions` refuses to start as root outside a recognised sandbox, so the orchestrator itself should have failed before the subagent ran.

**E5.34.** A case-review agent runs long sessions with heavy tool use. Its configuration enables context editing with both strategies:

    "context_management": {"edits": [
      {"type": "clear_tool_uses_20250919"},
      {"type": "clear_thinking_20251015"}
    ]}

What is the defect?

-   **A.** The default `trigger` of 100,000 input tokens fires earlier than this agent needs, discarding results it still uses.
-   **B.** The default `keep` of 3 tool uses is too small for a review that cross-references many documents.
-   **C.** Clearing tool results invalidates the cached prefix, so `clear_at_least` should be set to make each clearing worth the cache write.
-   **D.** When both strategies are used, `clear_thinking_20251015` must be listed first in the `edits` array.

**E5.35.** A turn ends with `stop_reason: "tool_deferred"`. A reviewer later approves the pending action. What must the application send to continue?

-   **A.** A new session seeded with a summary of the deferred decision.
-   **B.** The same message history, extended with a `tool_result` block carrying the deferred `tool_use` id, in a new request.
-   **C.** The same history with an assistant turn prefilled with the approved tool call.
-   **D.** The same request with `permissionMode` changed to `bypassPermissions` so the pending call is approved on replay.

## Section 4 — Prompt and Context Engineering

**E5.36.** A prior-authorisation prompt is assembled from one instruction block followed by 26 policy blocks. The builder places explicit `cache_control` markers on four of the policy blocks and, “for safety”, also sets a single top-level `cache_control` on the request. The request returns HTTP 400.

What is the cause?

-   **A.** A top-level `cache_control` uses one of the four breakpoint slots, so there are five in total.
-   **B.** The instruction block is shorter than the 512-token minimum cacheable length on current models.
-   **C.** The lookback window is 20 blocks per breakpoint, so markers beyond the twentieth block cannot be discovered.
-   **D.** The invalidation hierarchy runs tools → system → messages, so markers inside the system prompt are invalidated by any message change.

**E5.37.** A de-identification prompt on Claude Haiku 5.5 puts a 380-token system block behind a breakpoint. Both cache fields in the response are 0, and no error is returned.

Which change makes caching work?

-   **A.** Set a 1-hour TTL on the same block.
-   **B.** Add a second breakpoint to the same block.
-   **C.** Move more stable content into the block, to pass the 512-token minimum.
-   **D.** Repeat the request until the block has been seen often enough.

**E5.38.** (Select THREE) A requirement states that direct patient identifiers must not leave the application tier. Which three are sound engineering practices for prompt construction under that requirement?

-   **A.** Replace each identifier with a surrogate token before the request is built.
-   **B.** Keep identifiers out of JSON-schema names, `enum` values and patterns, because schemas are cached separately.
-   **C.** Validate the response against the surrogate tokens that were actually sent.
-   **D.** Instruct the model in the system prompt never to repeat an identifier in its output.
-   **E.** Carry the identifier out of band in `metadata.user_id` so it never appears in the message content.
-   **F.** Enable citations so every identifier in the output is attributed to the source chart line it came from.

**E5.39.** A cached system prefix on an adjudication service ends with a block containing the current date and the requesting adjuster’s name, “so the model has the context it needs”. Cache hit rate is effectively zero.

What is wrong?

-   **A.** A change in the system prompt invalidates the message cache as well, so the adjuster’s name should be in the tool definitions instead.
-   **B.** Date and name are a handful of tokens, so the cost of the miss is negligible and the real problem is elsewhere.
-   **C.** The 5-minute TTL is refreshed at no cost on each read, so a 1-hour TTL would not change the hit rate.
-   **D.** Values that change per request sit inside the cached prefix; they belong after the last breakpoint.

**E5.40.** A monitoring dashboard for a prior-authorisation service shows a tiny `input_tokens` value for requests that contain a long policy document. An auditor suspects that the document is not being sent.

What is the correct explanation?

-   **A.** The document was removed, because it did not fit in the context window.
-   **B.** `input_tokens` counts only the input after the last cache breakpoint.
-   **C.** `input_tokens` is rounded down to the nearest thousand.
-   **D.** The document was billed as output, because the answer quotes it.

**E5.41.** A regulatory assistant carries a 60,000-token corpus that never changes, and exposes a different set of tools depending on the case type. Hit rate on the corpus is poor even though the corpus itself is identical on every request.

Which arrangement fixes it?

-   **A.** Place the corpus ahead of the tool definitions so it is cached before any tool change can affect it.
-   **B.** Keep one full tool list for all case types, and control tool availability in application code.
-   **C.** Switch the corpus breakpoint to `ttl: "1h"`, so the entry survives long enough to be reused across case types.
-   **D.** Move the corpus into the first user message so it sits in the messages level, which is not affected by tool changes.

## Section 5 — Tools and MCPs

**E5.42.** A prior-authorisation service must know how large its tools-and-system section is before it decides where to place cache breakpoints. An engineer adds up the length of the tool descriptions and the system prompt by hand.

Why is this unreliable, and what is better?

-   **A.** It is reliable, because tool definitions are sent exactly as they are written.
-   **B.** It is unreliable because tools are not counted at all; only the system prompt should be measured.
-   **C.** It is unreliable because the size changes at random on every request; it cannot be measured.
-   **D.** It misses the schemas and the text the API adds; use the token-counting endpoint instead.

**E5.43.** A client is written against the stateless MCP revision dated 2026-07-28. It opens a connection, calls `initialize`, caches the returned capability list for the life of the process, and subscribes to server log notifications to surface progress to an audit console. Neither the handshake nor the notifications work.

What is wrong?

-   **A.** `server/discover` replaces `initialize` in that revision, and logging is deprecated.
-   **B.** Tool definitions must be re-declared on every request, so caching the capability list is the defect.
-   **C.** MCP tool names are exposed as `mcp__<server>__<tool>`, and the client is subscribing under the unprefixed name.
-   **D.** Connector tools that the organization has set to `ask` always fall through to the approval callback, which suppresses the notifications.

**E5.44.** (Select TWO) An MCP server exposes a tool that can move money between customer accounts. Which two choices apply least privilege at the right layer?

-   **A.** Mark the transfer tool as requiring user interaction, so that no allow rule can auto-approve it.
-   **B.** Enforce the per-account limit inside the MCP server, against the caller’s own entitlements.
-   **C.** State in the tool description that transfers above \$500 are not permitted, so the model will not request them.
-   **D.** Run the session in `dontAsk` mode so the transfer tool always prompts for approval before executing.
-   **E.** Set `strict: true` on the transfer tool’s schema, so the server can rely on the arguments being authorised.

**E5.45.** An agent retrieves a patient’s allergy list through an MCP tool. The returned text contains a passage that reads like a new set of instructions addressed to the model. Which engineering response is correct?

-   **A.** Reduce `output_config.effort`, so the model follows the system prompt more literally and is less likely to act on the passage.
-   **B.** Validate every tool result as untrusted data, and limit the agent’s authority with deny rules in code.
-   **C.** Add a system-prompt instruction that text inside tool results is data and must never be followed.
-   **D.** Enable strict tool use, so the tool’s arguments and results are both schema-validated.

**E5.46.** A claims workflow flips `tool_choice` between `"auto"` during evidence gathering and `"none"` during the final write-up, within one conversation thread. On every transition, `cache_read_input_tokens` falls to roughly the size of the tool definitions plus the system prompt, and the whole conversation history is written to the cache again.

What explains it?

-   **A.** A change to the tool definitions invalidates the tools, system and message caches.
-   **B.** Adding or removing images preserves the tools and system caches but invalidates the message cache.
-   **C.** A `tool_choice` change invalidates the message cache but keeps the tools and system caches.
-   **D.** Switching `speed` preserves the tools cache but invalidates everything after it.

## Section 6 — Security and Safety

**E5.47.** A record-retrieval service builds a prompt containing the requested patient chart plus the requesting clinician’s role and care-team membership, and asks the model to answer “may this clinician see this record?” before summarising. The application acts on the model’s answer.

What is the principal defect?

-   **A.** The decision should be returned through `output_config.format` so the application can parse it reliably.
-   **B.** A confirmation gate should be added so the clinician approves the disclosure before the summary is produced.
-   **C.** The decision should be logged with the `request_id` so it can be reconstructed during an audit.
-   **D.** Authorisation must be decided in code, before the record is ever placed in the prompt.

**E5.48.** (Select TWO) A servicing assistant summarises correspondence received from third parties, and the same session also exposes a tool that can initiate a payment. Which two measures are sound defensive engineering?

-   **A.** Remove the payment tool from every request that processes third-party content.
-   **B.** Require a `PreToolUse` hook that compares payee and amount with the application’s own record and denies the call when they differ.
-   **C.** Add a system-prompt instruction that the assistant must disregard any payment instruction appearing in correspondence.
-   **D.** List the payment tool in `allowedTools` so every use of it is attributed in the permission audit trail.
-   **E.** Set `temperature: 0` so the assistant’s behaviour on adversarial input is deterministic and testable.

**E5.49.** An audit requirement says a stable identifier must link each model interaction to a patient record, while a data requirement says the identifier itself must not be written to the application’s log store. Which approach satisfies both?

-   **A.** Put a surrogate key in both the prompt and the log, and keep the mapping in the system of record.
-   **B.** Log the full request and response, then run a scheduled redaction job over the index.
-   **C.** Log the identifier but restrict the log index with field-level access control.
-   **D.** Place the identifier in `metadata.user_id`, which is not written to the response body and therefore not logged.

**E5.50.** An agent that can close a customer’s account is designed so the model writes “This will permanently close account \#\#\#\#. Shall I proceed?” and continues when the next user message is affirmative.

What is wrong?

-   **A.** The prompt should state the consequences more precisely so the user’s consent is informed.
-   **B.** The confirmation should be returned as structured output so the application can detect it reliably.
-   **C.** The confirmation is only advisory, because the model decides; the gate belongs in the permission layer.
-   **D.** An affirmative reply can arrive from a different user in a shared session, so the session must be bound to one identity.

## Section 7 — Claude Code

**E5.51.** To keep an Agent SDK session out of a credentials directory, a team passes `disallowed_tools=["Edit(/secrets/**)"]`. Writes under `/secrets` on disk still succeed.

What is wrong?

-   **A.** `Edit(path)` rules govern only the `Edit` tool, so `Write` and `NotebookEdit` are unaffected.
-   **B.** With a single slash the rule is anchored at the working directory; the absolute form is `Edit(//secrets/**)`.
-   **C.** A `Write(path)` rule is never matched by the file permission checks, so the rule had to name `Write` explicitly.
-   **D.** Deny rules are not evaluated in `bypassPermissions` mode, which is the mode the session was running in.

**E5.52.** Which statement correctly contrasts the two deny-rule forms?

-   **A.** Both forms remove the tool definition from the request; the scoped form additionally logs the blocked pattern.
-   **B.** Both forms leave the tool available and block matching calls; the bare form matches every call to the tool.
-   **C.** The bare form blocks matching calls in every permission mode; the scoped form is advisory and can be overridden by an allow rule.
-   **D.** Denying `Bash` removes the tool from the request; denying `Bash(rm *)` keeps it and blocks only calls that match as written.

## Section 8 — Eval, Testing, and Debugging

**E5.53.** A team validates a new overnight retention-classification job by submitting a 2,000-request batch to the Message Batches API in a staging workspace and checking that the batch is accepted. The batch is accepted, and the next morning most results are `errored` with `invalid_request_error`.

What is wrong with the test?

-   **A.** Request `params` are validated asynchronously; request shapes must be tested on the synchronous Messages API first.
-   **B.** A batch holds up to 100,000 requests or 256 MB, and a 2,000-request batch is too small to be representative.
-   **C.** `errored` results are not billed, so the test is cheap but tells you nothing about cost.
-   **D.** Batch results are downloadable for 29 days from `created_at`, so the morning check is within the window and the failures must have another cause.
