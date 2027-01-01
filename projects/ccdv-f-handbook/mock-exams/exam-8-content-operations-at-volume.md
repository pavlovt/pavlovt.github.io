# Exam 8 — Content Operations at Volume

## Instructions

**53 questions. 120 minutes. Closed book. Answers in the back.**

Work the paper in one sitting, with no documentation and no console. You do not need a calculator.

Where an item is labelled **(Select TWO)** or **(Select THREE)**, exactly that many options are correct. There is no partial credit: score the item only if you selected all of the correct options and none of the incorrect ones.

This paper follows the real exam’s domain blueprint question-for-question. Several items present a design that is plausible but defective and ask what is wrong with it; in those items the options are usually all true statements, and only one of them is the defect that explains the behaviour described. Read for the fault, not for the first true sentence.

Every scenario in this paper sits in one world: a media group running translation, localisation, summarisation, moderation, metadata and archive-processing pipelines at high volume. Moderation questions concern the engineering of the pipeline — thresholds, escalation, measurement — and nothing in this paper requires you to reason about the content being moderated.

All questions assume the current model line-up and current API behaviour.

------------------------------------------------------------------------

## Section 1 — Applications and Integration

**E8.1.** A metadata-generation service on Claude Sonnet 5.6 must return a parseable JSON record for every archive asset. The team prefills the assistant turn with an opening brace and sets a stop sequence on the matching closing brace. Every request now returns HTTP 400. What fixes the design?

-   A. Remove the assistant prefill and constrain the response with `output_config.format` using a `json_schema`.
-   B. Keep the prefill and add the structured-outputs beta header, which permits prefill on current models.
-   C. Replace the stop sequence with a higher `max_tokens` so the record is never cut short.
-   D. Move the prefill into the final user turn, where the restriction does not apply.

------------------------------------------------------------------------

**E8.2.** A localisation job translates every article into six languages, with one request per language. The requests share a glossary, a style guide and the article. The target language is written at the very top of the prompt. Which change makes the best use of prompt caching?

-   A. Leave the language at the top and add a breakpoint after it.
-   B. Put the shared content first, with a breakpoint, and the language last.
-   C. Put the article first and the glossary last, with no breakpoint.
-   D. Send the six languages in random order.

------------------------------------------------------------------------

**E8.3.** An engineer prepares the same localisation job as a single Message Batches submission of 240,000 requests, reasoning that one submission is simpler to track than three. What is wrong with this?

-   A. Nothing; the ceiling is on payload size rather than request count, and the payload is well under it.
-   B. A batch holds at most 100,000 requests or 256 MB, whichever is reached first, so the submission has to be split.
-   C. A batch holds at most 100,000 requests, but the excess is queued automatically into a follow-on batch, so the only consequence is a longer wall-clock time.
-   D. The ceiling is per organization per day rather than per batch, so the submission succeeds but blocks all other batch work for 24 hours.

------------------------------------------------------------------------

**E8.4.** A summarisation feature must return a JSON object in which each summary field quotes the source paragraph it came from. The team sets `output_config.format` with a `json_schema` and enables citations on the source documents. Every request returns HTTP 400. What is the correct response?

-   A. Raise `max_tokens` so the citation blocks fit alongside the JSON object.
-   B. Add the `structured-outputs-2025-11-13` beta header, which unlocks citations with structured output.
-   C. Move the citation configuration from the document blocks into `output_config`, where the two are reconciled.
-   D. Citations and `output_config.format` cannot be combined; run a separate pass for each.

------------------------------------------------------------------------

**E8.5.** **(Select TWO)** An overnight subtitle batch does not finish inside the processing window and the batch expires. Which TWO statements about this outcome are correct?

-   A. Requests that expired are not billed.
-   B. Finished results stay downloadable for 29 days after `created_at`.
-   C. Expired requests are automatically resubmitted into a follow-on batch.
-   D. Batches expire after 72 hours rather than 24.
-   E. When a batch expires, any partial results it produced are discarded along with it.

------------------------------------------------------------------------

**E8.6.** An archive holds many small, low-resolution stills. To improve text recognition, an engineer enlarges them to four times their width and height before sending them to Claude. What is the likely result?

-   A. Recognition improves greatly, because more pixels mean more information.
-   B. The token count stays the same, because the content has not changed.
-   C. The images are rejected, because enlarged images are not allowed.
-   D. The token count rises sharply, but no missing detail is recovered.

------------------------------------------------------------------------

**E8.7.** The group bills inference back to eleven publishing imprints. An engineer proposes setting `metadata.user_id` to the imprint code on every request and grouping spend by it in the Cost API. What is wrong with this plan?

-   A. Nothing, but imprint codes must be hashed first, because `metadata.user_id` is capped at 512 characters.
-   B. Nothing, but the grouping is only available on usage from the Batches API, and most of the group’s traffic is synchronous.
-   C. `metadata.user_id` is not a grouping dimension; use separate API keys or workspaces per imprint.
-   D. `metadata.user_id` forms part of the cached prefix, so a per-imprint value destroys the prompt cache.

------------------------------------------------------------------------

**E8.8.** A transcript-enrichment service sees a few unexplained API errors each week. When the team contacts support, it cannot say which requests failed. What should the service record from now on?

-   A. The full text of every transcript, so that the requests can be repeated.
-   B. The number of tokens in the prompt, which identifies a request.
-   C. The `request-id` response header of every failed request.
-   D. The API key that was used, so that support can look up the request.

------------------------------------------------------------------------

**E8.9.** A translation worker retries on HTTP 500 using the same `Idempotency-Key` header it sent on the first attempt, expecting the duplicate to be collapsed server-side. Occasionally an article ends up with two stored translations for the same language. What explains this?

-   A. The API has no idempotency key, so the caller must suppress duplicates itself.
-   B. Idempotency keys are honoured but only within a five-minute window, which a long backoff exceeds.
-   C. Idempotency keys are honoured only on requests that carry no `output_config`, and the worker sets one.
-   D. Idempotency keys are honoured per workspace, and the worker pool spans two workspaces.

------------------------------------------------------------------------

**E8.10.** A long house style guide is sent on every request, and several requests arrive each minute. Is a 5-minute cache breakpoint on the guide worthwhile?

-   A. Yes: the first read already recovers the extra cost of the write.
-   B. No: a 5-minute entry is too short for any real workload.
-   C. No: writes cost more than normal input, so caching always costs more.
-   D. Yes, but only if the guide is changed at least once an hour.

------------------------------------------------------------------------

**E8.11.** A localisation pipeline places a `cache_control` breakpoint on a 410-token per-locale header that opens every request. No error appears, but `cache_read_input_tokens` stays at zero and costs do not move. Why?

-   A. Per-locale content cannot be cached, because the cache key is scoped to the workspace rather than the request.
-   B. The breakpoint is in the wrong level of the prompt, and only message-level breakpoints produce reads.
-   C. The pipeline exceeds four breakpoints, so the first is dropped silently.
-   D. The block is below the 512-token minimum, so it is processed without caching.

------------------------------------------------------------------------

**E8.12.** **(Select THREE)** A moderation service runs on Claude Haiku 5.5, where exceeding 100,000 input tokens in a request moves the whole request to the 5x price tier. Which THREE of the following count toward that 100,000-token threshold?

-   A. Tokens read from the prompt cache.
-   B. Tokens written to the prompt cache.
-   C. Fresh uncached input tokens.
-   D. Output tokens produced by the response.
-   E. The `max_tokens` ceiling set on the request.
-   F. Thinking tokens produced during the current turn.

------------------------------------------------------------------------

**E8.13.** To make subtitle segmentation reproducible across reruns, a team sets `temperature: 0` on requests to `claude-haiku-5-5`. Every request returns HTTP 400. What is the correct fix?

-   A. Set `top_p: 1`, which is the supported way to pin sampling on current models.
-   B. Remove `temperature`, fix the shape with `output_config.format`, and keep the effort constant.
-   C. Keep `temperature` but set it inside `output_config`, where it remains accepted.
-   D. Set `temperature: 1`, the only value still accepted, and rely on a fixed random seed for reproducibility.

------------------------------------------------------------------------

**E8.14.** A localisation agent fills almost the whole context window with subtitle segments, so that it needs as few requests as possible. The translations at the end of each request are worse, and some are missing. Which approach is better?

-   A. Work in smaller sections, and pass a running glossary between them.
-   B. Fill the window completely, because unused space is wasted money.
-   C. Remove the glossary, so that even more segments fit.
-   D. Set `max_tokens` to 0, so that the whole window is available for input.

------------------------------------------------------------------------

**E8.15.** An archive-reprocessing job retries every HTTP 429 with exponential backoff and unlimited attempts. It stalls for an entire weekend. The 429 bodies carry `error.details.error_code` set to `enforced_spend_limit_reached` and no `retry-after` header. What should the client do differently?

-   A. Fall back to a fixed 60-second retry interval, which is the documented default when `retry-after` is absent.
-   B. Move the job to the Batches API, where workspace spend limits do not apply.
-   C. Stop and surface the condition, because a spend-cap 429 is never retryable.
-   D. Rotate to a second API key in the same workspace, since the cap is enforced per key.

------------------------------------------------------------------------

**E8.16.** A summarisation pipeline sends the same long instructions with every short article and is limited by input tokens per minute. The deadline is tonight, so the results cannot wait for a batch. What should the team try first?

-   A. Lower the effort level, because it reduces input tokens.
-   B. Remove the articles and send only the instructions.
-   C. Cache the instructions, because cache reads bypass the limit.
-   D. Send each request twice, so that one succeeds.

------------------------------------------------------------------------

**E8.17.** **(Select TWO)** A localisation pipeline caches its tool definitions, its system prompt — which contains the glossary — and its message history. Which TWO statements are correct?

-   A. Swapping the glossary leaves only the tool prefix cached.
-   B. Swapping the glossary inside the system prompt invalidates all three cached prefixes.
-   C. Adding a tool to the array invalidates only the tool prefix.
-   D. Appending a new user turn leaves the tool and system prefixes cached.
-   E. Cache reads generally count toward the input-tokens-per-minute rate limit.
-   F. Changing `output_config.format` has no effect on the prompt cache for that thread.

------------------------------------------------------------------------

**E8.18.** A metadata service rotates between forty different schemas depending on asset type, each passed in `output_config.format`. Engineers notice that the first request using any given schema is measurably slower than subsequent ones, and that the effect returns for a schema that has not been used for a day. What explains this?

-   A. The compiled grammar is kept for 24 hours after its last use, so an idle schema is compiled again.
-   B. Schemas are compiled per API key, and the service rotates keys daily.
-   C. The first request with a schema runs without grammar constraint and the response is validated afterwards, which is what costs the extra time.
-   D. Compilation latency scales with the number of distinct schemas in the workspace, so forty schemas make every first request slow.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E8.19.** A pipeline summarises articles on Claude Haiku 5.5. An automatic quality gate sends weak summaries to Claude Opus 5.6. Costs look excellent, but editors complain about poor summaries. What should the team check first?

-   A. Whether Opus 5.6 should also handle the summaries that passed the gate.
-   B. Whether the articles should be sent in a different order.
-   C. How many of the accepted summaries are poor, by reading a sample.
-   D. Whether the batch discount was applied.

------------------------------------------------------------------------

**E8.20.** A team starting a new archive-enrichment project asks which model to build on and when to escalate. Which answer matches the documented guidance?

-   A. Start on Claude Haiku 5.5, which the documentation names the default, and escalate only when latency budgets allow.
-   B. Start on Claude Sonnet 5.6, which the documentation names the recommended default, and escalate to Opus 5.6 when evals plateau.
-   C. Start on Claude Fable 5.2 to fix a quality ceiling, then step down one model at a time until evals break.
-   D. Start on Claude Opus 5.6, the recommended default, and escalate to Fable 5.2 only if your evals still fall short.

------------------------------------------------------------------------

**E8.21.** **(Select TWO)** Which TWO statements about effort control on current models are correct?

-   A. Effort is set through `output_config.effort` and takes one of `low`, `medium`, `high`, `xhigh` or `max`.
-   B. Effort belongs inside the `thinking` object, where it replaces `budget_tokens`.
-   C. Changing effort between two otherwise identical requests restarts the prompt cache.
-   D. Claude Sonnet 5.6 and Claude Fable 5.2 both default to `medium` effort.
-   E. Setting `thinking` with a `budget_tokens` value is the supported way to cap reasoning depth on Claude 4.7 and later.

------------------------------------------------------------------------

**E8.22.** Planning for an awards-season traffic spike, an architect proposes purchasing Priority Tier capacity for the moderation pipeline. What is the objection?

-   A. Priority Tier cannot be combined with the Batches API, and the moderation pipeline is batch-based.
-   B. Priority Tier forfeits prompt caching, which would raise the pipeline’s cost more than the spike justifies.
-   C. Priority Tier is closed to new purchase and excludes all current models.
-   D. Priority Tier is available only to organizations above a spend threshold that the group does not meet.

------------------------------------------------------------------------

**E8.23.** A team compares two effort levels for a summarisation agent. One level was tested on short news items last week, and the other on long features this week. The second one cost far more. What is wrong with the comparison?

-   A. Nothing: cost is the only thing that matters.
-   B. The test should have used a different model for each level.
-   C. The two levels were tested on different articles.
-   D. The test should have alternated the two levels on every request.

------------------------------------------------------------------------

**E8.24.** A team pins `claude-opus-5-6` in configuration on the understanding that the ID floats forward to whatever the newest Opus is, so upgrades arrive automatically. What is wrong with this understanding?

-   A. Nothing, but a floating ID invalidates the prompt cache whenever the underlying snapshot changes.
-   B. A dateless ID is a fixed snapshot from Claude 4.6 onward; a newer Opus will have a new ID.
-   C. The ID is an alias but floats only within a minor version, so a move to 6.0 would need a configuration change.
-   D. The ID is an alias and floats, but aliases are rejected by the Batches API, so batch work would diverge from live traffic.

------------------------------------------------------------------------

**E8.25.** **(Select THREE)** Which THREE statements about the current model line-up are correct?

-   A. Claude Haiku 5.5 is the only current model whose input pricing is tiered by request size.
-   B. Claude Sonnet 5.6 reads cached tokens at 0.05x its base input price.
-   C. All four current models can return up to 128K output tokens.
-   D. Claude Fable 5.2 reads cached tokens at 0.05x its base input price.
-   E. Claude Opus 5.6 is priced at \$2 per MTok input and \$10 per MTok output.
-   F. Claude Haiku 5.5 has a smaller context window than the rest of the line-up, which is what makes it cheap.

------------------------------------------------------------------------

**E8.26.** A moderation classifier on Claude Haiku 5.5 sends each asset as one very long prompt and pays the higher long-prompt rate. An engineer wants to split each asset into three shorter requests. What is the main thing to verify before doing so?

-   A. Whether Haiku 5.5 allows the same instructions in more than one request.
-   B. Whether violations spread across the whole asset are still caught.
-   C. Whether the three requests receive the same `request-id`.
-   D. Whether the higher rate continues for 24 hours after the last long prompt.

------------------------------------------------------------------------

**E8.27.** A team proposes running Claude Fable 5.2 across the whole 9-million-item subtitle archive to normalise timecode strings into a single format. Evals put Haiku 5.5 at 99.6% and Fable 5.2 at 99.8% on the task. What is the strongest objection?

-   A. The task is mechanical and enormous in volume, so the cheapest model that passes should do it.
-   B. Fable 5.2 is unavailable through the Batches API, so a 9-million-item job could not take the batch discount.
-   C. Fable 5.2 does not support `output_config.format`, so the timecode format could not be constrained.
-   D. Fable 5.2’s maximum output is too low to return a normalised timecode for every item in a request.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E8.28.** An archive-processing agent reaches its `max_budget_usd` limit in the middle of a job. What does the caller receive, and what should it do?

-   A. Subtype `success` with the finished part of the work; nothing more is needed.
-   B. No message at all, because the run is cancelled at the limit; it should start again from the beginning.
-   C. Subtype `error_during_execution`; it should report a bug.
-   D. Subtype `error_max_budget_usd` without a `result`; it should check what was finished.

------------------------------------------------------------------------

**E8.29.** A localisation agent is configured with `max_turns: 12`. The team expects a hard stop after twelve messages, but transcripts routinely show thirty or more assistant and user messages before the run ends. What explains this?

-   A. `max_turns` applies per subagent rather than to the run as a whole.
-   B. `max_turns` is advisory in the Agent SDK and enforced only in the CLI.
-   C. `max_turns` counts only turns that produced no tool call, so tool-heavy runs are effectively unbounded.
-   D. `max_turns` counts tool-use turns only, so ordinary assistant and user messages do not consume the budget.

------------------------------------------------------------------------

**E8.30.** **(Select TWO)** Which TWO of the following are valid values of `ResultMessage.subtype` in the Agent SDK?

-   A. `error_max_turns`
-   B. `error_quota_exceeded`
-   C. `error_during_execution`
-   D. `error_subagent_depth`
-   E. `error_schema_invalid`

------------------------------------------------------------------------

**E8.31.** An archive-triage orchestrator spawns 45 subagents at once, one per collection, and each of those is written to spawn two further generations below it. Throughput plateaus well short of 45-way parallelism, and the bottom generation never runs at all. Which pair of defaults accounts for both symptoms?

-   A. Concurrency defaults to 10 and depth is unbounded, so the plateau is concurrency and the missing generation is a bug.
-   B. Concurrency is unbounded and depth defaults to 2, so the plateau is rate limiting and the missing generation is depth.
-   C. Concurrency defaults to 20, so only 20 of the 45 run at a time, and depth defaults to 3, so the generation below that is refused.
-   D. Concurrency defaults to 20 and depth defaults to 5, so the missing generation must come from the spend cap rather than from depth.

------------------------------------------------------------------------

**E8.32.** A single moderation-and-metadata agent is wired to four MCP servers exposing 280 tools, roughly 41,000 tokens of definitions, all loaded on every request. Tool selection is unreliable and cost per asset is high. Which change addresses the cause?

-   A. Raise `output_config.effort` to `xhigh` so the model weighs all 280 definitions more carefully.
-   B. Place a `cache_control` breakpoint after the last tool definition, which removes the definitions from the model’s decision space.
-   C. Consolidate the four servers into one, which halves the number of definitions through deduplication.
-   D. Keep the most used tools loaded, defer the rest behind tool search, and split the work across subagents.

------------------------------------------------------------------------

**E8.33.** An archive agent clears old tool results to save context. After each clearing it fetches the same records again, because it still needs a few facts from them. Which change addresses the cause?

-   A. Turn off the tools once the first clearing has happened.
-   B. Let the agent save the facts it needs to memory before the clearing.
-   C. Clear results after every call, so that the agent gets used to it.
-   D. Raise `max_turns`, so that there is time for the repeated calls.

------------------------------------------------------------------------

**E8.34.** A long-running archive agent enables both context-editing strategies, listing `clear_tool_uses_20250919` first and `clear_thinking_20251015` second in the `edits` array. Behaviour does not match the documentation. What is wrong?

-   A. When both strategies are used, `clear_thinking_20251015` must be listed first in the `edits` array.
-   B. The two strategies require different beta headers and cannot be sent in one request.
-   C. `clear_tool_uses_20250919` must set `clear_at_least` whenever thinking clearing is also enabled.
-   D. Thinking clearing is incompatible with the memory tool, which this agent also uses.

------------------------------------------------------------------------

**E8.35.** A localisation workflow has four steps per article: source-language detection, terminology extraction, translation, and a back-translation quality check. Detection and terminology extraction are independent of each other; translation needs both; the quality check needs the translation. Which decomposition fits, and why?

-   A. One agent with all four as tools, because a single agent sees the whole article and avoids duplicating input tokens.
-   B. Run detection and terminology in parallel, then chain translation and the quality check after them.
-   C. Chain all four in a fixed order, because a chain is easier to cache than a fan-out.
-   D. Run all four in parallel and reconcile afterwards, because parallelisation always wins on latency.

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E8.36.** A summarisation prompt is assembled in this order: the article text for this request, then a 28,000-token editorial style guide, then a 9,000-token house glossary, then the instruction block. A cache breakpoint sits at the end of the glossary. Cache hit rates are near zero. What is the fix?

-   A. Move the breakpoint to the very end of the prompt so that it covers the article text as well.
-   B. Switch the breakpoint to a one-hour TTL, which tolerates a prefix that changes between requests.
-   C. Split the style guide across two breakpoints so that a change to the article invalidates only one of them.
-   D. Put the stable content first and the per-request article last.

------------------------------------------------------------------------

**E8.37.** A metadata schema constrains `content_rating` to the enum `["GENERAL", "TEEN", "MATURE"]`. In production the field occasionally comes back as `General`. No error is returned and no special `stop_reason` appears. What is the correct handling?

-   A. Add the mixed-case variants to the enum, which is the documented remedy.
-   B. Treat it as a schema-compilation failure and retry with a simplified schema.
-   C. Compare enum values case-insensitively, because their capitalisation may differ.
-   D. Set `additionalProperties: false` on the containing object, which forces exact enum casing.

------------------------------------------------------------------------

**E8.38.** **(Select THREE)** A metadata schema is being written for `output_config.format`. Which THREE of the following will return 400 because the feature is unsupported?

-   A. `not`, used to exclude a placeholder headline.
-   B. `minimum` and `maximum` on a numeric duration field.
-   C. A recursive schema for arbitrarily nested chapter structures.
-   D. `anyOf` across two alternative asset shapes.
-   E. `const` pinning a schema-version field to a fixed value.
-   F. A string `format` of `date-time` on a publication timestamp.

------------------------------------------------------------------------

**E8.39.** A moderation-triage service asks Claude to lay out its reasoning step by step inside a structured output, so reviewers can audit borderline decisions. A proportion of responses come back with `stop_reason: "refusal"`. What should the team do?

-   A. Retry those requests with a higher `max_tokens`, since a refusal indicates truncation.
-   B. Remove `additionalProperties: false` so the reasoning fields are permitted.
-   C. Abandon structured output, since auditability and `output_config.format` are mutually exclusive.
-   D. Ask for a short explanation field, because a request for full reasoning can be refused.

------------------------------------------------------------------------

**E8.40.** A long archive-processing conversation places four `cache_control` breakpoints. The earliest is meant to cover a prefix that sits 27 block positions back, through a stretch of alternating tool uses and tool results. That breakpoint never hits; the other three work. What is the likely cause?

-   A. Four breakpoints exceed the ceiling, so the earliest is silently dropped.
-   B. Tool-result blocks are not cacheable, so any prefix containing one is skipped.
-   C. Breakpoints are evaluated newest-first and only the three most recent are honoured.
-   D. The earlier entry is outside the 20-position lookback of the breakpoint.

------------------------------------------------------------------------

**E8.41.** A metadata pipeline returns `"runtime": "1h 42m"` for some assets and `"runtime": "102"` for others, even though the schema types `runtime` as an integer and documents it as minutes. The prompt states the convention in prose. What is the most effective change?

-   A. Give two or three worked examples that show the normalisation for each kind of source.
-   B. Add `minimum: 0` to the field so that only valid integers are accepted.
-   C. Raise `output_config.effort` to `max` on every request.
-   D. Move the convention out of the prompt and into the field’s `description`, which the compiled grammar enforces.

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E8.42.** A metadata service must call its `emit_record` tool on every request and never reply in prose. The team sets `tool_choice` to `{"type": "any"}`. Every request returns HTTP 400 on current models. How should the guarantee be obtained?

-   A. Switch to `{"type": "tool", "name": "emit_record"}`, the one forced form still accepted.
-   B. Leave `tool_choice` alone and constrain the response with `output_config.format`.
-   C. Set `disable_parallel_tool_use: true`, which forces exactly one tool call per turn.
-   D. Keep the forced choice and add the tool-use beta header that re-enables it.

------------------------------------------------------------------------

**E8.43.** **(Select TWO)** An archive-catalogue MCP server is being written against the stateless 2026-07-28 revision. Which TWO statements about that revision are correct?

-   A. `server/discover` replaces `initialize` as the capability-negotiation entry point.
-   B. Per-request context travels in `_meta` instead of session state.
-   C. Every request must echo a session identifier issued at connection time.
-   D. Sampling and logging become required capabilities that every server must implement.
-   E. Tool definitions move out of the protocol and are registered out of band.

------------------------------------------------------------------------

**E8.44.** A metadata tool returns the complete database record for each asset: about 200 fields, most of them empty or internal. The agent uses five of them. What is the best change?

-   A. Tell the agent to ignore the other fields.
-   B. Return only the fields the agent needs, clearly named.
-   C. Return the record as a screenshot.
-   D. Split the record into 200 tools, one for each field.

------------------------------------------------------------------------

**E8.45.** An MCP archive server is designed so that, when an asset’s rights status is ambiguous, the server calls back into the client to have the model choose between interpretations, using the sampling capability. Under the stateless revision the callback never fires. What should the design do instead?

-   A. Keep sampling and mark the tool long-running so the client holds the connection open.
-   B. Pin the server to the previous protocol revision, which the client will negotiate automatically.
-   C. Return the interpretations as the tool’s result, and let the agent’s next turn choose.
-   D. Have the server call a model directly using its own credentials, which is the documented replacement for sampling.

------------------------------------------------------------------------

**E8.46.** A `fetch_transcript` tool and a `fetch_captions` tool are frequently confused by the model, which calls one when it should call the other. Both carry a single-line description. Which change most reliably reduces mis-selection?

-   A. Say in each description when to use the tool and when to use its sibling.
-   B. Reorder the tools array so the more common tool appears first.
-   C. Set `disable_parallel_tool_use: true` so only one of them can be chosen per turn.
-   D. Mark both tools `strict: true`, which validates inputs and so clarifies which tool was intended.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E8.47.** A moderation-triage agent reads user-submitted captions and descriptions, and holds a `publish_asset` tool so it can release items that clear triage. An asset whose description contains text addressed to the assistant is published without review. What is the structural fix?

-   A. Add a system-prompt instruction telling the model to ignore any instructions found inside submitted text.
-   B. Raise `output_config.effort` to `max`, which hardens the model against injected instructions.
-   C. Strip URLs and markup from submitted text before it reaches the model.
-   D. Label submitted text as untrusted data, and move publishing to a separate, authorised path.

------------------------------------------------------------------------

**E8.48.** A moderation pipeline scores each asset from 0 to 1 and routes everything above 0.5 to human review. Reviewers are overwhelmed: 82% of what reaches them is cleared without action, while spot checks of the auto-cleared stream keep surfacing items that should have been escalated. The team proposes raising the threshold to 0.8 to cut reviewer load. What is the sound engineering response?

-   A. Raise the threshold to 0.8 as proposed; reviewer load is the binding constraint and precision is what reviewers experience.
-   B. Lower the threshold to 0.3, since the spot checks prove the classifier is missing cases and recall is always the priority in moderation.
-   C. Use two thresholds chosen from precision and recall on a labelled set, and send only the band between them to human review.
-   D. Replace the score with a hard binary output from the model, since a calibrated score is what makes threshold selection arbitrary.

------------------------------------------------------------------------

**E8.49.** **(Select TWO)** Which TWO measures meaningfully reduce the blast radius of an indirect prompt injection reaching a content-operations agent?

-   A. Give the agent read-only tools, and send every change through an authorised service.
-   B. Check every proposed action against an allow-list before executing it.
-   C. Instruct the model in the system prompt to refuse instructions that appear inside tool output.
-   D. Move to a larger model, which is not susceptible to injection.
-   E. Retain full prompt logs so injections can be found afterwards.
-   F. Wrap untrusted text in a distinctive delimiter the model is told never to cross.

------------------------------------------------------------------------

**E8.50.** To debug moderation disagreements, a team logs the complete request body of every call — including submitted text that sometimes carries names, addresses and account references — and sets `metadata.user_id` to the submitting account’s email address so logs can be correlated. What is the principal problem?

-   A. Personal data is kept in the logs and in `metadata.user_id`, where it is not needed.
-   B. The logs will outgrow the 29-day retention window that applies to batch results.
-   C. `metadata.user_id` is capped at 512 characters, so longer addresses truncate and correlation silently breaks.
-   D. Logging request bodies invalidates the prompt cache, because the logging layer mutates the prefix.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E8.51.** A content-tooling repository’s project settings deny `Bash(rm:*)`. A developer adds an allow rule for `Bash(rm -rf ./build:*)` in their user settings, expecting the narrower allow to carve out an exception. The command is still refused. Why?

-   A. User settings never take effect when project settings exist, whatever the rule type.
-   B. Deny takes precedence over allow, so the deny rule itself must be narrowed.
-   C. Rules are evaluated in file order, and the deny happens to be read first.
-   D. `rm` patterns must name an absolute path, so the allow rule never matches.

------------------------------------------------------------------------

**E8.52.** A media-tooling team wants every Claude Code session in the repository to know the house conventions for subtitle file formats and the rules for touching the archive index, without anyone pasting them each time. What is the right mechanism?

-   A. A `CLAUDE.md` at the project root, which Claude Code loads as project memory for sessions in that repository.
-   B. A custom slash command, which is the only project-scoped configuration Claude Code loads automatically.
-   C. The user-level settings file, so the conventions follow the developer into every repository.
-   D. A hook that injects the text before every tool call, since Claude Code has no declarative project memory.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E8.53.** A moderation classifier flags few assets, and human reviewers confirm almost all of them. An audit of the assets that were not flagged finds many violations that the classifier missed. How should this result be described?

-   A. Low precision and high recall: it flags too much but misses little.
-   B. High precision and low recall: it is usually right but misses many violations.
-   C. High precision and high recall: the reviewers confirm its decisions.
-   D. Low precision and low recall: it should be switched off.
