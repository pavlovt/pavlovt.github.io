# Exam 7 — Commerce and Catalogue Systems

## Instructions

**53 questions. 120 minutes. Closed book. Answers in the back.**

Work the paper in one sitting, with no documentation and no console. You do not need a calculator.

Where an item is labelled **(Select TWO)** or **(Select THREE)**, exactly that many options are correct. There is no partial credit: score the item only if you selected all of the correct options and none of the incorrect ones.

This paper follows the real exam’s domain blueprint question-for-question. Several items present a design that is plausible but defective and ask what is wrong with it; in those items the options are usually all true statements, and only one of them is the defect that explains the behaviour described. Read for the fault, not for the first true sentence.

Every scenario in this paper sits in one world: a large online retailer’s catalogue and merchandising platform. All questions assume the current model line-up and current API behaviour.

------------------------------------------------------------------------

## Section 1 — Applications and Integration

**E7.1.** A catalogue service sends one large product photograph and several tiny thumbnails in each request. The team wants to reduce image tokens. Where should it start?

-   A. With the thumbnails, because every image has the same fixed cost.
-   B. With the number of requests, because images are billed per request.
-   C. With the large photograph, because image tokens follow pixel area.
-   D. With the file names, because long names are counted as image tokens.

------------------------------------------------------------------------

**E7.2.** An attribute-extraction service on Claude Sonnet 5.6 must return parseable JSON for every product. To guarantee this, the team prefills the assistant turn with an opening brace and sets a stop sequence on the closing brace. Every request now returns HTTP 400. Which single change fixes the design?

-   A. Remove the prefill and constrain the response with `output_config.format`.
-   B. Keep the prefill but move it into the system prompt, where prefill restrictions do not apply.
-   C. Add stop sequences for the closing brace of each nested object as well as the outermost one.
-   D. Raise `max_tokens` so that a long attribute object is never truncated mid-structure.

------------------------------------------------------------------------

**E7.3.** **(Select TWO)** A merchandising team must generate descriptions for 80,000 SKUs overnight. Their design: one Message Batches submission containing all 80,000 requests; `stream: true` on each request so a progress bar can be driven from the token stream; results joined back to SKUs by the position of each result in the downloaded file; and a `custom_id` scheme that reuses the same SKU identifier in tomorrow’s batch. Which TWO elements of this design are defects?

-   A. `stream: true` is rejected by the Batches API, so every request fails validation.
-   B. Batch results are returned in arbitrary order, so results must be joined on `custom_id` rather than on position.
-   C. 80,000 requests exceeds the per-batch request ceiling, so the submission is rejected outright.
-   D. Reusing the same `custom_id` in a later batch is prohibited, because `custom_id` must be globally unique across an organization.
-   E. `params` are validated synchronously at submission, so a single bad request rejects the whole batch.

------------------------------------------------------------------------

**E7.4.** Every night a job regenerates descriptions for the whole catalogue through the Message Batches API. The product data of only a few percent of the items changes from one day to the next. Which change saves the most?

-   A. Move the job to the synchronous API, so that errors are seen sooner.
-   B. Raise the cache TTL on the shared instructions.
-   C. Submit only the items whose data has changed since the last run.
-   D. Ask for two descriptions per item, so that one can be used the next night.

------------------------------------------------------------------------

**E7.5.** A review-summarisation feature must return a JSON object whose fields each quote the review they came from. The team sets `output_config.format` with a `json_schema` and also enables citations on the review documents. Every request returns HTTP 400. What is the correct response?

-   A. Raise `max_tokens` so the citation blocks fit alongside the JSON object.
-   B. Set `output_config.effort` to `high` so Claude emits citation markers inside the JSON string fields.
-   C. Replace `output_config.format` with the deprecated `output_format` parameter, which permits citations.
-   D. Citations and `output_config.format` cannot be combined; run two separate passes.

------------------------------------------------------------------------

**E7.6.** A catalogue taxonomy is sent as a stable prefix on every request. The team is considering a 1-hour cache breakpoint. When does the 1-hour entry become cheaper than sending the taxonomy uncached?

-   A. Immediately, because writing to the cache is free.
-   B. After two reads, because the write costs double the normal input price.
-   C. Only when it is read every five minutes.
-   D. Never, because the 1-hour TTL is meant for latency, not for cost.

------------------------------------------------------------------------

**E7.7.** The platform serves 900 third-party merchants. Finance wants per-merchant inference cost. An engineer proposes setting `metadata.user_id` to the merchant ID on every request and then grouping spend by that field. What is wrong with this plan?

-   A. Nothing, but the merchant ID must be hashed first, because `metadata.user_id` is capped at 512 characters.
-   B. Nothing, but the Usage and Cost APIs group by `metadata.user_id` only for requests submitted through the Batches API.
-   C. `metadata.user_id` is not a grouping dimension; use separate API keys or workspaces.
-   D. `metadata.user_id` is part of the cached prefix, so a per-merchant value destroys the prompt cache on every request.

------------------------------------------------------------------------

**E7.8.** During a large sale, some requests from a search reranker fail with HTTP 529 and an `overloaded_error`. The team’s own rate limits are not close to being reached. How should the client react?

-   A. Ask for a higher rate limit, because 529 means the account’s limit was reached.
-   B. Treat the error as permanent and drop the request.
-   C. Retry with increasing, slightly random delays, because the load is temporary.
-   D. Send the same request ten times at once, so that one gets through.

------------------------------------------------------------------------

**E7.9.** **(Select THREE)** On a catalogue-extraction request to Claude Sonnet 5.6 that carries tool definitions, which THREE of the following are billed as **input** tokens?

-   A. The tool definitions themselves.
-   B. The tool-use system prompt overhead that is added whenever `tools` is present.
-   C. The thinking tokens Claude produces while working on the current turn.
-   D. The `max_tokens` value, which reserves output capacity and is charged whether or not it is used.
-   E. The `tool_result` content your application sends back to the model.
-   F. The `cache_control` breakpoints, which carry a small per-breakpoint surcharge.

------------------------------------------------------------------------

**E7.10.** A nightly catalogue backfill retries failed requests. On HTTP 500 the client resends the request with the same `Idempotency-Key` header it generated for the first attempt, on the assumption that a duplicate will be collapsed server-side. Occasionally a SKU ends up with two generated descriptions. What explains this?

-   A. The API has no idempotency key, so the caller must suppress duplicates.
-   B. Idempotency keys are honoured only on the Batches API endpoints, not on individual batch requests.
-   C. The key works but expires after five minutes, so a long exponential backoff defeats it.
-   D. The key works only on requests that carry no `tools`, and the backfill sends tools.

------------------------------------------------------------------------

**E7.11.** A review-clustering request should include as many customer reviews as possible within the context window. The team divides the window by the average review length, and some requests are rejected for being too long. What is the best correction?

-   A. Ask for a shorter answer, because only the output can exceed the window.
-   B. Reserve room for the fixed parts and the output, and count the reviews’ real tokens.
-   C. Send the reviews as a single line without spaces, so that they use fewer tokens.
-   D. Raise `max_tokens` to the size of the window.

------------------------------------------------------------------------

**E7.12.** A team places a `cache_control` breakpoint on a 380-token brand-voice block that opens every merchandising-copy request. No error is returned, but `cache_read_input_tokens` is zero on every request and costs do not fall. Why?

-   A. The breakpoint is on a system block, and only message blocks can be cached.
-   B. Brand-voice text changes too often for the five-minute TTL to help.
-   C. A second breakpoint later in the prompt silently supersedes the first.
-   D. The block is below the 512-token minimum, so it is not cached.

------------------------------------------------------------------------

**E7.13.** Fifty catalogue workers start at the same moment and send requests with the same long prefix. All fifty write the prefix to the cache, and the pool immediately hits its input-token limit. What is the best fix?

-   A. Send one request first, and start the others once its response begins.
-   B. Give each worker its own copy of the prefix with the worker’s name at the top.
-   C. Remove the breakpoint, because uncached input does not count toward the limit.
-   D. Set a different effort level for each worker.

------------------------------------------------------------------------

**E7.14.** To make attribute extraction reproducible, a team sets `temperature: 0.2` on requests to `claude-sonnet-5-6`. Every request returns HTTP 400. What is the correct fix?

-   A. Set `top_k: 1` instead, which is the supported way to pin sampling on current models.
-   B. Remove `temperature`, and fix the answer’s shape with `output_config.format`.
-   C. Keep `temperature` but move it inside `output_config`, where it is still accepted.
-   D. Set `temperature: 0`, which is the one value still accepted on current models.

------------------------------------------------------------------------

**E7.15.** A merchandising request always sends all 24 photographs of a product, although the question is usually about its colour. What is the most sensible improvement?

-   A. Send the photographs in 24 separate requests with the same question.
-   B. Join all the photographs into one very large image.
-   C. Leave it as it is, because only the first image is billed.
-   D. Send only the one or two photographs that the question needs.

------------------------------------------------------------------------

**E7.16.** **(Select TWO)** A catalogue agent caches its tool definitions, its system prompt and its message history. Between two requests the team adds one new tool to the array and changes `output_config.effort` from `medium` to `high`. Which TWO statements about the cache are correct?

-   A. Adding a tool invalidates the cached tool, system and message prefixes.
-   B. Adding a tool invalidates only the cached tool prefix; the system and message prefixes survive.
-   C. Changing `output_config.effort` invalidates at least the cached message prefix.
-   D. Changing `output_config.effort` has no effect on the prompt cache, because it governs output rather than input.
-   E. Adding an image to the newest user turn invalidates the cached tool prefix.
-   F. Changing the system prompt invalidates the cached tool prefix as well.

------------------------------------------------------------------------

**E7.17.** A catalogue backfill is wrapped in a generic retry policy: any HTTP 429 is retried with exponential backoff and unlimited attempts. One night the job stops making progress and burns a worker pool for six hours against a wall of 429s. The response bodies carry `error.details.error_code` set to `enforced_spend_limit_reached` and no `retry-after` header. What should the client do differently?

-   A. Stop the job and alert someone, because a spend-cap 429 is never retryable.
-   B. Honour `retry-after` when present and otherwise retry after exactly 60 seconds, which is the documented default for this error.
-   C. Switch the job to the Batches API, where workspace spend limits are not enforced.
-   D. Retry on a different API key in the same workspace, since the cap is per key.

------------------------------------------------------------------------

**E7.18.** An enrichment pipeline extracts attributes on Claude Haiku 5.5 and then writes merchandising copy on Claude Sonnet 5.6. The copy is several paragraphs long. The team wants to reduce the total cost. Which stage should it examine first?

-   A. The extraction stage, because it runs first.
-   B. The extraction stage, because Haiku 5.5 has the higher price per token.
-   C. Both equally, because each stage handles the same items.
-   D. The copy stage, because it has the dearer model and the longer output.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E7.19.** Design one runs Claude Haiku 5.5 and repeats failed items on Claude Sonnet 5.6. Design two runs Claude Sonnet 5.6 and sends its rare failures to a human reviewer. What is the fairest way to compare them?

-   A. Compare the price of the first model call in each design.
-   B. Compare the total cost per accepted item, including repeats and human review.
-   C. Compare the number of model calls, because fewer calls are always cheaper.
-   D. Compare the accuracy of the first pass and ignore what follows.

------------------------------------------------------------------------

**E7.20.** A new team asks which model to start a catalogue enrichment project on, and when they should move up. Which answer matches the documented guidance?

-   A. Start on Claude Haiku 5.5, because the documentation names it the default for all new projects, and move to Sonnet 5.6 only if latency allows.
-   B. Start on Claude Sonnet 5.6, which the documentation names the recommended default, and move to Fable 5.2 whenever cost permits.
-   C. Start on Claude Fable 5.2 to establish a quality ceiling, then step down one model at a time until evals break.
-   D. Start on Claude Opus 5.6, the recommended default, and move to Fable 5.2 only if your evals still fall short.

------------------------------------------------------------------------

**E7.21.** Ahead of a peak trading season, an architect proposes buying Priority Tier capacity for the catalogue enrichment service so that seasonal traffic is guaranteed served latency. What is wrong with this proposal?

-   A. Priority Tier applies only to the Batches API, which the enrichment service does not use.
-   B. Priority Tier guarantees throughput but forfeits the batch discount, which would cost more than the peak is worth.
-   C. Priority Tier is closed to new purchase and excludes all current models.
-   D. Priority Tier cannot be combined with prompt caching, so the enrichment service would lose its cache hits.

------------------------------------------------------------------------

**E7.22.** **(Select TWO)** Which TWO statements about effort control on current models are correct?

-   A. Effort is set through `output_config.effort` and takes one of `low`, `medium`, `high`, `xhigh` or `max`.
-   B. Effort is set as a field inside the `thinking` object, alongside the thinking type.
-   C. Claude Opus 5.6, Sonnet 5.6 and Haiku 5.5 default to `medium` effort, while Claude Fable 5.2 defaults to `high`.
-   D. Claude Sonnet 5.6 defaults to `low` effort, which is why it is the fastest of the non-Haiku models.
-   E. Changing effort between two otherwise identical requests preserves the prompt cache, because effort is not part of the cached prefix.

------------------------------------------------------------------------

**E7.23.** A team wants to compare `medium` and `high` effort for its catalogue agent on a long shared prefix. It plans to alternate the two levels from one request to the next. What should it do instead?

-   A. Run the two levels at the same time in a single request.
-   B. Remove the prefix during the test, so that caching plays no role.
-   C. Run all the requests for one level first, and then the same items for the other.
-   D. Test only `high`, because the results for `medium` can be estimated.

------------------------------------------------------------------------

**E7.24.** A team pins `claude-sonnet-5-6` in configuration on the understanding that the ID will float forward to whatever the newest Sonnet is, so they will get upgrades for free. What is wrong with this understanding?

-   A. Nothing, but floating IDs invalidate the prompt cache whenever the underlying snapshot changes.
-   B. A dateless ID is a fixed snapshot from Claude 4.6 onward; a newer Sonnet will have a new ID.
-   C. The ID is an alias, but it floats only within a minor version, so a move from 5.6 to 6.0 would need a configuration change.
-   D. The ID is an alias and will float, but aliases are unavailable on the Batches API, so batch jobs would diverge from live traffic.

------------------------------------------------------------------------

**E7.25.** A reranker on Claude Haiku 5.5 sends one request with a prompt of more than 100,000 tokens. An engineer proposes splitting it into two smaller requests, although the shared instructions would then be sent twice. What is the best judgement?

-   A. Reject it, because sending any text twice always costs more.
-   B. Test it, because the base rate can outweigh the repeated text.
-   C. Reject it, because Haiku 5.5 does not accept two requests for the same query.
-   D. Accept it without testing, because splitting never changes the results.

------------------------------------------------------------------------

**E7.26.** **(Select THREE)** Which THREE statements about the current model line-up are correct?

-   A. All four current models have a 1M-token context window.
-   B. Claude Fable 5.2 costs \$8 per MTok input and \$40 per MTok output.
-   C. Claude Haiku 5.5 is the only current model with tiered input pricing.
-   D. Claude Opus 5.6 reads cached tokens at 0.1x its base input price.
-   E. Claude Sonnet 5.6 is the documented recommended default for most workloads.
-   F. Claude Haiku 5.5 reads cached tokens at 0.025x its base input price.

------------------------------------------------------------------------

**E7.27.** A team proposes running Claude Fable 5.2 over all 2 million SKUs to normalise unit-of-measure strings into a fixed enum, arguing that the best model will give the best data. Evals show Haiku 5.5 at 99.1% and Fable 5.2 at 99.4% on this task. What is the strongest objection?

-   A. The task is simple and high-volume, so the cheapest model that passes should do it.
-   B. Fable 5.2 cannot be used through the Batches API, so a 2-million-SKU job could not be discounted.
-   C. Fable 5.2 does not support `output_config.format`, so the enum could not be enforced.
-   D. Fable 5.2’s context window is too small to hold the unit-of-measure enum alongside the SKU payload.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E7.28.** A merchandising agent runs with `max_budget_usd` set. The spend is just below the limit when the next response arrives and takes it over. How does the run end?

-   A. With subtype `error_max_budget_usd`, after the response has been completed and billed.
-   B. With subtype `success`, because the last response is cancelled before it is billed.
-   C. With subtype `error_max_budget_usd`, with the spend held at exactly the limit and the rest not billed.
-   D. With subtype `error_during_execution`, because going over the limit is an execution error.

------------------------------------------------------------------------

**E7.29.** An Agent SDK catalogue agent is configured with `max_turns: 10`. The team expects the run to stop after ten messages of any kind, but runs routinely contain far more than ten assistant and user messages before they end. What explains this?

-   A. `max_turns` counts only the turns in which the agent produced no tool call, so tool-heavy runs are effectively unbounded.
-   B. `max_turns` is advisory on the Agent SDK and only enforced on the CLI.
-   C. `max_turns` counts subagent turns against the parent’s budget, so the parent’s own count never reaches ten.
-   D. `max_turns` counts tool-use turns only, so plain assistant and user messages do not consume the budget.

------------------------------------------------------------------------

**E7.30.** A catalogue-audit plan fans out one subagent per product category. The orchestrator spawns 60 subagents at once and expects all 60 to run concurrently; each of those is written to spawn its own grandchildren, which spawn a further level. Observed behaviour: work proceeds but throughput plateaus, and the deepest level never runs. What are the two defaults at work?

-   A. Subagent concurrency defaults to 10 and depth is unlimited, so the plateau is concurrency and the missing level is a bug.
-   B. Subagent concurrency is unlimited and depth defaults to 2, so the plateau is rate limiting and the missing level is depth.
-   C. Subagent concurrency defaults to 20, so only 20 of the 60 run at a time, and subagent depth defaults to 3, so the fourth level is refused.
-   D. Subagent concurrency defaults to 20 and depth defaults to 5, so the missing level must come from the spend cap rather than depth.

------------------------------------------------------------------------

**E7.31.** **(Select TWO)** Which TWO of the following are valid values of `ResultMessage.subtype` in the Agent SDK?

-   A. `error_max_budget_usd`
-   B. `error_rate_limited`
-   C. `error_max_structured_output_retries`
-   D. `error_tool_denied`
-   E. `error_context_overflow`

------------------------------------------------------------------------

**E7.32.** A single catalogue agent is wired to five MCP servers exposing 320 tools in total, about 48,000 tokens of definitions, all loaded on every request. Tool selection accuracy is poor and cost per task is high. Which change addresses the cause?

-   A. Keep the most used tools loaded, defer the rest behind tool search, and split the work across subagents.
-   B. Raise `output_config.effort` to `max` so the model reads all 320 definitions more carefully before choosing.
-   C. Place a `cache_control` breakpoint on the last tool definition, which removes the definitions from the model’s decision space.
-   D. Move the tool definitions into the system prompt, where they are not counted against tool-selection confusion.

------------------------------------------------------------------------

**E7.33.** A catalogue agent enables `clear_tool_uses_20250919` with its default settings. Each tool call returns a long catalogue page. What happens as the run gets longer?

-   A. All tool results are deleted after every turn.
-   B. The run stops when the context reaches 100,000 tokens.
-   C. Older tool results are cleared, and the three most recent are kept.
-   D. The system prompt is shortened to make room for new results.

------------------------------------------------------------------------

**E7.34.** A long-running enrichment agent enables both context-editing strategies. The `edits` array lists `clear_tool_uses_20250919` first and `clear_thinking_20251015` second. The team reports that behaviour is not what the documentation describes. What is wrong?

-   A. The two strategies cannot be combined in one request; one must be applied client-side.
-   B. `clear_thinking_20251015` requires its own beta header, separate from the one `clear_tool_uses_20250919` needs.
-   C. `clear_tool_uses_20250919` must specify `clear_at_least` whenever thinking clearing is also enabled.
-   D. When both are used, `clear_thinking_20251015` must be listed first in the `edits` array.

------------------------------------------------------------------------

**E7.35.** Catalogue enrichment has four independent sub-tasks per SKU — attribute extraction, category assignment, a safety-and-compliance flag, and copy generation — of which only copy generation depends on the others. Which decomposition is the better fit, and why?

-   A. One agent with all four as tools, because a single agent sees the whole SKU and avoids duplicated input tokens.
-   B. Run the three independent tasks in parallel, then generate the copy from their joined output.
-   C. Chain all four in a fixed sequence, because a chain is easier to cache than a fan-out.
-   D. Run all four in parallel and reconcile conflicts afterwards, because parallelisation always dominates chaining on latency.

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E7.36.** A merchandising-copy prompt is assembled in this order: the SKU payload for this request, then the 30,000-token brand style guide, then the 12,000-token category taxonomy, then the instruction block. A cache breakpoint sits at the end of the taxonomy. Cache hit rates are near zero. What is the fix?

-   A. Put the stable content first and the per-request SKU payload last.
-   B. Move the breakpoint to the very end of the prompt so that it covers the SKU payload too.
-   C. Switch the breakpoint to a one-hour TTL, which tolerates a changing prefix.
-   D. Split the style guide across two breakpoints so that a change to the SKU payload invalidates only one of them.

------------------------------------------------------------------------

**E7.37.** An extraction schema constrains `size_unit` to the enum `["CM", "IN", "MM"]`. In production the field sometimes comes back as `cm`. No error is returned and no special `stop_reason` appears. What is the correct handling?

-   A. Add the lowercase variants to the enum, which is the documented remedy.
-   B. Treat it as a schema-compilation failure and retry the request with a simplified schema.
-   C. Compare enum values case-insensitively, because their capitalisation may differ.
-   D. Set `additionalProperties: false` on the parent object, which forces exact enum casing.

------------------------------------------------------------------------

**E7.38.** A team wants Claude to explain its reasoning step by step inside the structured output it returns for each SKU, so that merchandisers can audit borderline category assignments. They add a `reasoning_steps` array to the schema and ask for detailed step-by-step reasoning in the prompt. A fraction of requests come back with `stop_reason: "refusal"`. What should they do?

-   A. Retry those requests with a higher `max_tokens`, since a refusal on a structured request indicates truncation.
-   B. Remove `additionalProperties: false` so the extra reasoning fields are permitted.
-   C. Drop structured output entirely; auditability and `output_config.format` are mutually exclusive.
-   D. Ask for a short explanation field, because a request for full reasoning can trigger a refusal.

------------------------------------------------------------------------

**E7.39.** **(Select THREE)** A catalogue extraction schema is being written for `output_config.format`. Which THREE of the following features are **not** supported and will return 400?

-   A. `oneOf` across two alternative product shapes.
-   B. `minimum` and `maximum` on a numeric weight field.
-   C. A recursive schema for nested category trees.
-   D. `anyOf` across two alternative attribute shapes.
-   E. An internal `$ref` to a definition elsewhere in the same schema.
-   F. `enum` over a fixed list of string values.

------------------------------------------------------------------------

**E7.40.** A long catalogue conversation places four `cache_control` breakpoints, the earliest of which is intended to cover a 26-block prefix of alternating tool uses and tool results. That breakpoint never produces a hit, while the other three work. What is the likely cause?

-   A. Four breakpoints exceed the ceiling, so the earliest is silently dropped.
-   B. The earlier entry is outside the 20-position lookback of the breakpoint.
-   C. Tool-result blocks cannot be cached, so any breakpoint whose prefix contains one is ignored.
-   D. Breakpoints are evaluated newest-first and only the three most recent are honoured.

------------------------------------------------------------------------

**E7.41.** Attribute extraction returns `"weight": "2.5 kg"` for some SKUs and `"weight": "2500 g"` for others, even though the schema types `weight` as a number and `weight_unit` as an enum. The prompt explains the convention in prose. What is the most effective change?

-   A. Give two or three worked examples that show the normalisation, with grams and with kilograms.
-   B. Add `minimum: 0` to the `weight` field so that only valid numbers are accepted.
-   C. Set `output_config.effort` to `max` on every request.
-   D. Move the convention from the prompt into the field’s `description`, which is enforced by the compiled grammar.

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E7.42.** A catalogue service must call its `extract_attributes` tool on every request and never answer in prose. The team sets `tool_choice` to `{"type": "tool", "name": "extract_attributes"}`. Every request returns HTTP 400 on the current models. What is the right way to get the same guarantee?

-   A. Set `tool_choice` to `{"type": "any"}`, which is the supported form of forcing on current models.
-   B. Set `disable_parallel_tool_use: true`, which has the side effect of forcing a single tool call.
-   C. Keep `tool_choice` forced and add the tool-use beta header that re-enables it.
-   D. Leave `tool_choice` at its default and constrain the response with `output_config.format`.

------------------------------------------------------------------------

**E7.43.** A catalogue agent calls `update_price` with the price as text, such as “12.99 EUR”, although the schema asks for a number. The downstream system rejects the call. Which change prevents this most reliably?

-   A. Ask the model politely to be careful with numbers.
-   B. Set `strict: true` on the tool, to enforce its schema.
-   C. Raise the effort level for all requests.
-   D. Accept any value and store it as text.

------------------------------------------------------------------------

**E7.44.** **(Select TWO)** A supplier-inventory MCP server is being written against the stateless 2026-07-28 revision. Which TWO statements about that revision are correct?

-   A. `server/discover` replaces `initialize` as the capability-negotiation entry point.
-   B. Per-request context travels in a `_meta` field instead of session state.
-   C. The revision introduces a mandatory session identifier that every request must echo.
-   D. Sampling and logging are promoted to required capabilities in this revision.
-   E. The revision removes tool definitions from the protocol in favour of out-of-band registration.

------------------------------------------------------------------------

**E7.45.** An MCP inventory server is designed so that, when a SKU lookup is ambiguous, the server calls back to the client to have the model pick between candidates, using the sampling capability. Under the stateless revision the callback never fires. What should the design do instead?

-   A. Keep sampling but mark the tool as long-running so the client holds the connection open.
-   B. Move the disambiguation into the server’s own logic by calling a model directly from the server.
-   C. Return the candidates as the tool’s result, and let the agent’s next turn choose between them.
-   D. Re-enable sampling by pinning the server to the previous protocol revision, which the client negotiates automatically.

------------------------------------------------------------------------

**E7.46.** A price-lookup tool is mis-selected: the model calls it when it should call the promotions tool. Both tools have one-line descriptions. Which change most reliably reduces mis-selection?

-   A. Rename the tools so the price tool sorts first in the array.
-   B. Say in each description when to use the tool and when to use the other one.
-   C. Set `disable_parallel_tool_use: true` so the model can only pick one.
-   D. Mark both tools `strict: true`, which validates inputs and therefore clarifies intent.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E7.47.** A review-summarisation agent reads seller-supplied product reviews and has access to a `set_price` tool so it can apply approved promotional prices. A review containing instructions addressed to the assistant causes a price change. What is the structural fix?

-   A. Label review text as untrusted data, and take the write tool away from the agent that reads it.
-   B. Add a line to the system prompt instructing the model to ignore any instructions found inside reviews.
-   C. Run the summariser at `output_config.effort: max`, which makes the model less susceptible to injected instructions.
-   D. Strip HTML tags and URLs from reviews before they reach the model.

------------------------------------------------------------------------

**E7.48.** **(Select TWO)** Which TWO measures meaningfully reduce the blast radius of an indirect prompt injection reaching a catalogue agent?

-   A. Give the agent read-only tools, and send every change through human approval.
-   B. Check the agent’s proposed actions against an allow-list before executing them.
-   C. Instruct the model in the system prompt to refuse any instruction that appears in tool output.
-   D. Raise the model tier, since larger models are not susceptible to injection.
-   E. Log the full prompt of every request so injections can be found after the fact.
-   F. Wrap untrusted text in a distinctive delimiter string that the model is told never to cross.

------------------------------------------------------------------------

**E7.49.** Suppliers submit product descriptions as HTML. The team wants to pass that HTML to the model for cleanup and attribute extraction. Which handling is soundest?

-   A. Pass the HTML as-is in the system prompt, since the system prompt is the authoritative channel.
-   B. Concatenate the HTML directly after the instructions with no separator, so the model reads it as one continuous task.
-   C. Let the model execute any embedded scripts in the HTML so that dynamically generated attributes are captured.
-   D. Put the HTML in a labelled user-turn block, and validate the extracted attributes before writing them.

------------------------------------------------------------------------

**E7.50.** To debug extraction failures, a team logs the full request body of every catalogue call, including the review excerpts that sometimes contain customer names and order references, and sets `metadata.user_id` to the reviewing customer’s email address so logs can be correlated. What is the principal problem?

-   A. The log volume will exceed the retention window for batch results.
-   B. `metadata.user_id` is capped at 512 characters, so long email addresses are truncated and correlation breaks.
-   C. Personal data leaks twice: into the logs, and into `metadata.user_id`, which needs an opaque ID.
-   D. Logging request bodies invalidates the prompt cache, because the logging middleware mutates the prefix.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E7.51.** A catalogue repository’s Claude Code settings deny `Bash(git push:*)` at the project level. A developer adds an allow rule for `Bash(git push origin feature/*:*)` in their user settings, expecting the narrower allow to carve out an exception. Pushes are still refused. Why?

-   A. User settings are always overridden by project settings, whatever the rule type.
-   B. The allow rule’s pattern does not match, because `git push` patterns must name a full ref.
-   C. Permission rules are evaluated in file order, and the deny rule happens to come first.
-   D. Deny takes precedence over allow, so the deny rule itself has to be narrowed.

------------------------------------------------------------------------

**E7.52.** A catalogue team wants every Claude Code session in the repository to know the SKU schema conventions and the house style for migration scripts, without a developer having to paste them each time. What is the right mechanism?

-   A. Put the conventions in a `CLAUDE.md` at the project root, which is loaded as project memory.
-   B. Put them in a custom slash command, which is the only project-scoped configuration Claude Code reads automatically.
-   C. Put them in the user-level settings file, so they apply to every repository the developer opens.
-   D. Put them in a hook that injects the text before each tool call, since there is no declarative project memory.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E7.53.** An attribute-extraction eval reports 97.2% field-level accuracy across a sample of 5,000 SKUs, yet merchandisers keep finding wrong values on exactly the attributes they care about. The sample was drawn uniformly at random from the live catalogue. What is the most likely explanation, and the right fix?

-   A. The sample is too small; raise it to 50,000 SKUs and the discrepancy will resolve.
-   B. The easy, common attributes dominate the average; report precision and recall for each attribute.
-   C. Accuracy is the wrong metric for extraction; replace it with output-token cost per SKU as a proxy for quality.
-   D. The eval must be run on the same model snapshot as production, and a snapshot mismatch explains the gap.
