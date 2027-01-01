# Exam 6 — Scale and Latency

**Instructions.** 53 questions, 120 minutes, closed book. Single-answer questions have four options; multiple-response questions are marked “(Select TWO)” or “(Select THREE)” and are scored all-or-nothing. Answers and worked explanations are in the back of the volume.

Every scenario in this exam is set in consumer-scale, latency-critical engineering: high request rates, strict tail-latency budgets, mobile clients, streaming interfaces, and cost that only matters because it is multiplied by volume.

> **This is the hardest tier in this book.** Exams 5 and 6 are deliberately calibrated above the real exam. A score here is a diagnostic of depth, not a predicted exam result — do not read it as one.

## Section 1 — Applications and Integration

**E6.1.** A consumer chat app has a p99 time-to-first-token budget of 400 ms. The team enables `speed: "fast"` on `claude-opus-5-5` across the whole endpoint to meet it, accepting the higher price. TTFT does not move.

What is wrong?

-   **A.** Fast mode is not available with the Message Batches API, so the streaming path and the background path now behave differently.
-   **B.** Fast mode does not improve time to first token, which depends on the uncached prompt and the model tier.
-   **C.** Fast mode has a dedicated rate limit separate from standard Opus limits, and the endpoint is being throttled against it.
-   **D.** Switching between fast and standard speed invalidates the prompt cache, so the endpoint is paying a cache write it did not pay before.

**E6.2.** A streaming interface sometimes shows half an answer and then nothing more. The logs show HTTP 200 for these requests.

What is the client most likely missing?

-   **A.** A higher `max_retries` value, which repairs a stream while it is running.
-   **B.** A larger screen buffer for long answers.
-   **C.** A second request that asks for the closing event.
-   **D.** Handling for `error` events, which can arrive after the 200 status.

**E6.3.** A routing layer on Claude Haiku 5.5 classifies tens of millions of messages a day. About a third of them are single words such as “thanks” or “stop”.

Which change saves the most with the least risk?

-   **A.** Handle the fixed, obvious messages with simple rules in code.
-   **B.** Send the single-word messages to a larger model to be sure.
-   **C.** Combine all of a day’s messages into one request.
-   **D.** Raise the effort level, so that fewer messages are classified wrongly.

**E6.4.** A mobile autocomplete endpoint places its 300-token system prompt behind a `cache_control` marker and reports no cost change at all after the deployment. No error appears in the logs.

What is happening?

-   **A.** The 20-block lookback window cannot reach a breakpoint placed at the start of the system prompt.
-   **B.** A single top-level `cache_control` consumes one of four breakpoint slots, which the endpoint has already used.
-   **C.** The prefix is below the 512-token minimum, so it is processed without caching and without an error.
-   **D.** The default 5-minute TTL expires between requests at this endpoint’s arrival rate.

**E6.5.** To create headroom against output-token-per-minute throttling at peak, a team clamps `max_tokens` to 256 on every request across a consumer endpoint. Answers are now truncated and the throttling is unchanged.

What is wrong?

-   **A.** ITPM is estimated when a request starts and adjusted to the actual count during the request, so the clamp affects the wrong limit.
-   **B.** `max_tokens` does not count toward OTPM, so the clamp only truncates output.
-   **C.** The `anthropic-ratelimit-*-remaining` token headers are rounded to the nearest thousand, so the measurement that motivated the clamp was too coarse.
-   **D.** The `tokens-*` headers report the most restrictive limit in effect, which may be ITPM rather than OTPM.

**E6.6.** (Select THREE) Which three measures genuinely reduce p99 latency on a high-QPS streaming endpoint?

-   **A.** Keep the uncached suffix after the last breakpoint small.
-   **B.** Stream the response, so that the client can render it progressively.
-   **C.** Route the short-answer majority of traffic to `claude-haiku-5-5`.
-   **D.** Raise `max_tokens` so the request is never truncated mid-answer.
-   **E.** Set `inference_geo: "us"` so requests are served from closer infrastructure.
-   **F.** Set `temperature: 0` so the model commits to tokens more quickly.

**E6.7.** A consumer endpoint uses `output_config.format` and generates a slightly different schema for every user. Many requests start with a noticeable delay that other endpoints do not have.

Which change is most likely to remove the delay?

-   **A.** Stream the response, so that the schema is checked later.
-   **B.** Give every user a longer `max_tokens` value.
-   **C.** Put the schema into the system prompt as well.
-   **D.** Use one shared schema with optional fields for all users.

**E6.8.** A mobile client sets `output_config.effort: "low"` for short prompts and `"high"` for long ones, switching between them inside a single conversation thread to trade latency against quality. Cache hit rate on the thread collapses.

What explains it?

-   **A.** Changing `output_config.effort` between requests restarts the prompt cache.
-   **B.** `claude-sonnet-5-6` defaults to `medium` effort, so the `"low"` and `"high"` requests both diverge from it.
-   **C.** Setting effort explicitly to the model’s own default does not invalidate the cache.
-   **D.** Effort belongs in `output_config` rather than inside `thinking`, and a misplaced value is silently ignored.

**E6.9.** A consumer endpoint reads a very long cached prefix on every request. A reviewer multiplies the prefix length by the peak request rate, compares it with the input-tokens-per-minute limit and concludes that the design cannot work.

What is wrong with the review?

-   **A.** The limit is measured per hour, so the peak does not matter.
-   **B.** The limit applies to output only.
-   **C.** Cache reads do not count toward the limit.
-   **D.** The limit is lifted automatically when traffic is high.

**E6.10.** A mobile client retries any request that exceeds a 5-second client timeout, on the assumption that a timed-out request did not reach the model. At peak the team sees duplicate charges and, occasionally, two different answers delivered for one user action.

What is wrong?

-   **A.** HTTP 529 `overloaded_error` indicates capacity rather than a rate limit, and the client does not distinguish it.
-   **B.** The API has no idempotency key, so the retry is a second billed request; deduplicate in the application.
-   **C.** The `retry-after` header must be honoured, and a fixed 5-second client timeout ignores it.
-   **D.** The SDK already retries twice by default, so the client’s retry is the third attempt.

**E6.11.** A nightly recommendation refresh scores millions of items with synchronous requests. The team wants to move it to the Message Batches API for the 50% discount. A loader writes the first result to the first item, the second to the second, and so on.

What must change for the move to be safe?

-   **A.** Nothing, because results are returned in the order they were submitted.
-   **B.** Each item must go into a batch of its own, so that the order is preserved.
-   **C.** The loader must wait one hour, after which the results are sorted.
-   **D.** The loader must match results by `custom_id` and accept a longer wait.

**E6.12.** A mobile session on `claude-opus-5-5` sends requests with `speed: "fast"` and `max_retries=0`, falling back to a standard-speed retry whenever a fast-mode 429 is returned. Sessions that hit the fallback show a large latency and cost spike on the fallback turn and on every turn after it.

What explains it?

-   **A.** Switching between fast and standard speed invalidates the prompt cache, so the prefix is written again.
-   **B.** Fast mode has a dedicated rate limit with its own `anthropic-fast-*` headers, which the client is not reading.
-   **C.** `max_retries=0` also disables retries for transient 5xx and overloaded errors, which must be handled separately.
-   **D.** `usage.speed` reports which speed actually served the request, and the client is not recording it.

**E6.13.** (Select TWO) Which two signals let a client confirm it received fast-mode capacity and how much fast-mode headroom remains?

-   **A.** `usage.speed` in the response body.
-   **B.** `anthropic-fast-output-tokens-remaining`.
-   **C.** `anthropic-ratelimit-output-tokens-remaining`.
-   **D.** `anthropic-priority-output-tokens-remaining`.
-   **E.** `usage.inference_geo`.

**E6.14.** A mobile app uploads camera photos at full size, although the assistant only needs to recognise the product in the picture. Uploads are slow on mobile networks, and image tokens are expensive.

Which single change helps with both?

-   **A.** Ask the model for a shorter description.
-   **B.** Upload the photos twice in parallel.
-   **C.** Resize the photos on the phone before the upload.
-   **D.** Cache each photo with a 1-hour TTL.

**E6.15.** A streaming mobile endpoint on `claude-opus-5-6` loses connections regularly on cellular networks. On disconnect the client re-sends the original request from the beginning, so users see the answer restart.

What should it do instead?

-   **A.** Prefill an assistant turn with the text already received, so the model continues from that point.
-   **B.** Raise `max_tokens` so the generation has room to complete before the connection drops.
-   **C.** Fall back to a non-streaming request, which completes in one round trip and cannot be interrupted partway.
-   **D.** Resume with a user message that carries the text already delivered, from the last complete block.

**E6.16.** A chat endpoint adds a new `cache_control` breakpoint at the end of every turn, “so the tail of the conversation always stays warm”. After a few turns, requests start returning HTTP 400.

What is wrong?

-   **A.** The 20-block lookback window is exceeded once the conversation grows past 20 blocks.
-   **B.** A prompt may carry at most four breakpoints, so the fifth one returns 400.
-   **C.** One-hour entries must precede five-minute entries, and turn-by-turn breakpoints interleave them.
-   **D.** Cache writes count toward ITPM, so a breakpoint per turn exhausts the input-token limit.

**E6.17.** A request uses two cache breakpoints: a 1-hour TTL for the tool definitions and system prompt, and a 5-minute TTL for the recent conversation.

Which rule applies when TTLs are mixed?

-   **A.** Entries with the longer TTL must come before those with the shorter TTL.
-   **B.** Entries with the shorter TTL must come first, because they expire first.
-   **C.** Mixed TTLs are not allowed, so the request is rejected.
-   **D.** All entries take the shorter TTL.

**E6.18.** (Select THREE) Which three reduce the per-request bill on a 40,000,000-request-per-day `claude-haiku-5-5` endpoint without changing the model?

-   **A.** Keep the total prompt, cache included, below 100,000 tokens.
-   **B.** Move repeated content above the last breakpoint, to bill it as cache reads.
-   **C.** Move the non-interactive traffic to the Message Batches API.
-   **D.** Enable `speed: "fast"` to finish requests sooner and spend less time generating.
-   **E.** Set `inference_geo: "us"` to serve requests from a cheaper geography.
-   **F.** Raise `max_tokens` so requests are not retried after truncation.

## Section 2 — Model Selection and Optimization

**E6.19.** Every request goes to Claude Haiku 5.5 first, and a small share is escalated to Claude Opus 5.6, which starts again from scratch.

How should the average cost per request be modelled?

-   **A.** As the Haiku cost only, because escalations are rare.
-   **B.** As the average of the Haiku price and the Opus price.
-   **C.** As the Haiku cost for all requests, plus Opus for the escalated share.
-   **D.** As the Opus cost only, because Opus is the more expensive model.

**E6.20.** A design review proposes `claude-fable-5-2` for a mobile reply-suggestion endpoint with a 600 ms p99 budget and tens of millions of requests per day, on the grounds that it is the strongest available model.

What must the reviewer say?

-   **A.** Fable 5.2 is the slowest and most expensive model; this path belongs on Haiku 5.5 or Sonnet 5.6.
-   **B.** All four current models offer a 1M context window and 128K maximum output, so context is not the differentiator here.
-   **C.** Fable 5.2 has adaptive thinking that is always on, which the endpoint cannot disable.
-   **D.** Effort can be lowered to `low`, which narrows the latency gap against the smaller models.

**E6.21.** A team migrates a streaming endpoint from `claude-opus-5-5` to `claude-sonnet-5-5` for the lower per-token price, leaving every other parameter unchanged. p99 latency rises and the bill falls far less than projected.

Which fact explains both observations?

-   **A.** Cache reads are 0.05x of base on both models, so the caching saving the projection assumed does not materialise.
-   **B.** Both models have a 1M context window, so the prompt is processed identically and the difference must lie in the client.
-   **C.** Fast mode is not available on Sonnet 5.5, so the throughput the endpoint previously had is lost.
-   **D.** Sonnet 5.5 defaults to `high` effort and Opus 5.5 to `medium`, so the new model produces more output.

**E6.22.** (Select TWO) Which two statements about `speed: "fast"` are correct for a consumer-scale deployment?

-   **A.** It has its own rate limit, separate from the standard limits.
-   **B.** It is unavailable with the Message Batches API.
-   **C.** It reduces time to first token by up to 2.5x.
-   **D.** It is available on `claude-haiku-5-5`, which is the right pairing for the highest request rates.
-   **E.** Prompt-caching multipliers do not stack with fast-mode pricing, so cached prefixes are billed at standard rates.

**E6.23.** An endpoint on Claude Opus 5.5 writes long travel plans, and users watch the text appear. A second endpoint returns one-word labels. The team wants to pay for fast mode on only one of them.

Which endpoint should get it?

-   **A.** The label endpoint, because short answers gain the most from faster output.
-   **B.** The travel-plan endpoint, because fast mode speeds up the generation of long output.
-   **C.** Neither, because fast mode works only in batches.
-   **D.** Either one, because fast mode shortens the time to first token equally.

**E6.24.** To improve conversational continuity at peak, a `claude-haiku-5-5` endpoint begins appending the last 40 turns of history to every request. Token volume rises by about 40%; the bill rises by far more, and only on some requests.

What explains it?

-   **A.** Cache reads do not count toward ITPM, so the rate-limit headroom masked the cost increase until it was large.
-   **B.** Context editing could trim the history server-side, which the endpoint is not using.
-   **C.** Some requests now pass 100,000 tokens in total, and those pay the higher rate on input and output.
-   **D.** Haiku 5.5 has a 1M context window, so the history fits and the cost increase must come from output.

**E6.25.** (Select THREE) Which three statements about cache-read pricing are correct?

-   **A.** Cache reads are 0.05x of base input price on Opus 5.6 and Sonnet 5.6.
-   **B.** Cache reads are 0.025x of base input price on `claude-fable-5-2`.
-   **C.** Cache reads are 0.1x of base input price on `claude-haiku-5-5`.
-   **D.** Cache reads are 0.1x of base input price on all current models.
-   **E.** Cache-read pricing does not stack with the Message Batches discount.
-   **F.** Cache reads count toward ITPM on all current models.

**E6.26.** A latency-critical endpoint must choose between `claude-opus-5-6` at `low` effort and `claude-haiku-5-5` at its default effort. The team’s eval shows the two at quality parity on this task, and prompts stay well under 100,000 tokens.

Which choice is correct and why?

-   **A.** Haiku 5.5, because at equal quality it is far cheaper and faster, and the prompts stay short.
-   **B.** Opus 5.6 at `low` effort, because a larger model at reduced effort degrades more gracefully under unusual input.
-   **C.** Opus 5.6, because `low` effort reduces output tokens enough to close the price gap.
-   **D.** Haiku 5.5, because it is the only current model on which fast mode is available.

**E6.27.** A service configuration reads `model: "claude-opus-5-6"` with the comment: “alias — picks up the newest snapshot automatically, so no migration work is needed.”

What must the reviewer say?

-   **A.** The Models API exposes a `line` field that should be read rather than parsing the model ID.
-   **B.** Lifecycle status is published on the model deprecations page, which the team should monitor.
-   **C.** Anthropic commits to a minimum of 60 days’ notice before deprecation, which is enough time to react.
-   **D.** Dateless IDs are fixed snapshots, so nothing upgrades by itself; plan the migration.

## Section 3 — Agents and Workflows

**E6.28.** To cut wall-clock latency on a consumer agent, a design fans out 200 concurrent subagents per user request. Measured latency improves far less than projected, and the service begins hitting its input-token-per-minute limit at a fraction of the expected QPS.

What explains both symptoms?

-   **A.** Default subagent depth is 3, so most of the fan-out never runs.
-   **B.** Only 20 subagents run at once, and each one adds its own input tokens.
-   **C.** Subagents inherit the parent’s permission mode, so their tool calls are denied and retried.
-   **D.** `max_turns` counts tool-use turns only, so the subagents exceed their turn budgets.

**E6.29.** An Agent SDK session sets `max_budget_usd` as a safety limit. Finance asks for a guarantee that no run will ever exceed that figure.

What should the team answer?

-   **A.** The guarantee holds, because the SDK cancels any response that would exceed the limit.
-   **B.** The guarantee holds, as long as `max_turns` is set as well.
-   **C.** A run can go slightly over, because the budget is checked after each response.
-   **D.** The setting is only a label for reports and never stops a run.

**E6.30.** A consumer shopping agent runs long sessions with `clear_tool_uses_20250919` at its defaults. p99 latency is acceptable most of the time but spikes sharply and periodically, always on a turn following heavy tool use.

What is happening, and what is the fix?

-   **A.** Each clearing invalidates the cached prefix and forces a large write; set `clear_at_least` and raise the trigger.
-   **B.** The default `keep` of 3 tool uses is discarding results the agent then re-fetches.
-   **C.** `context_management.applied_edits` appears in the final `message_delta`, so the spikes are only visible after the fact.
-   **D.** The token counting endpoint reports `original_input_tokens` alongside `input_tokens`, which the team should use to preview savings.

**E6.31.** (Select TWO) A consumer agent must never block waiting for a human. Which two statements are correct?

-   **A.** `permissionMode: "dontAsk"` turns every call that would prompt into a denial, without ever invoking the `canUseTool` callback.
-   **B.** A check that must run on every call belongs in a `PreToolUse` hook, not in `canUseTool`.
-   **C.** `permissionDecision: "defer"` is the right choice, because the deferred call resolves automatically when no reviewer responds.
-   **D.** `permissionMode: "auto"` never blocks and never denies, because a classifier resolves every action.
-   **E.** `allowedTools` constrains `bypassPermissions`, so the two can be combined to get a non-blocking, restricted agent.

**E6.32.** Which statement about `stop_reason: "tool_deferred"` is correct for a latency-critical consumer path?

-   **A.** The turn continues server-side while the approval is pending, so the request’s latency is unbounded.
-   **B.** The deferral is resolved by resending the request with `permissionMode` relaxed.
-   **C.** Deferral adds a fixed, bounded delay and is therefore safe inside a request-scoped budget.
-   **D.** The turn ends until the application resumes it, so it does not suit a p99 budget.

**E6.33.** A consumer agent is deployed with no `max_turns` set and a 2-second p99 budget on the user-visible request. Median latency is fine; the tail is terrible and unbounded.

What is wrong?

-   **A.** Nothing limits the number of tool-use turns, so the tail has no ceiling; set `max_turns`.
-   **B.** `max_budget_usd` should be used instead, since it bounds cost and latency together.
-   **C.** Default subagent concurrency is 20, which bounds the fan-out but not the depth.
-   **D.** Permission prompts are blocking, and without a mode the agent will wait for a callback that never answers.

**E6.34.** A consumer agent must answer within two seconds. It first asks the model which lookup to run, waits for the tool, and then asks the model again to write the answer. In practice every request needs the same lookup.

What is the best redesign?

-   **A.** Raise `max_turns`, so that the agent can work in parallel.
-   **B.** Raise the effort level, so that the first response is better.
-   **C.** Run the lookup in code first, and call the model once with the result.
-   **D.** Split the answer between two subagents.

**E6.35.** A consumer agent adds a `PreToolUse` hook that calls an external policy service over the network to authorise each tool call. Correctness improves; p99 latency rises by more than the policy service’s own response time.

What explains it?

-   **A.** The hook runs on every tool call, so its latency is added again on every turn.
-   **B.** A hook that returns `allow` does not skip the deny and ask rules, so each call is evaluated twice.
-   **C.** Hook denies apply even in `bypassPermissions`, which forces the session out of its fast path.
-   **D.** The hook runs in a subprocess whose startup cost exceeds the policy service’s response time.

## Section 4 — Prompt and Context Engineering

**E6.36.** A mobile assistant’s system prompt says “be brief”, yet many answers fill several screens. The team wants consistent short answers.

Which prompt change is most likely to work?

-   **A.** Write “be brief” three times, in capital letters.
-   **B.** Remove the instruction, because models choose the right length themselves.
-   **C.** Lower `max_tokens`, so that long answers are cut off.
-   **D.** Describe the format exactly, for example at most two sentences, with an example.

**E6.37.** (Select TWO) Which two measures shrink the uncached suffix on a streaming chat endpoint?

-   **A.** Place the last breakpoint after the stable conversation history.
-   **B.** Put volatile values, such as the timestamp, after the last breakpoint.
-   **C.** Add a fifth `cache_control` breakpoint so more of the prompt is covered.
-   **D.** Set `inference_geo: "us"` so the prefix is cached closer to the client.
-   **E.** Raise `max_tokens` so fewer requests are needed per answer.

**E6.38.** A personalisation feature toggles web search on and off per user within a single conversation thread. The 50,000-token system corpus, which never changes, misses on every toggle.

What explains it?

-   **A.** Toggling web search changes the tool definitions, which invalidates the tools cache and everything after it.
-   **B.** The toggle invalidates the system and message caches, so it must stay constant for a whole thread.
-   **C.** The corpus exceeds the 20-block lookback window once the history grows.
-   **D.** Web search results are appended above the breakpoint, changing the cached prefix.

**E6.39.** An assistant on the Claude API makes several tool calls in parallel in each turn. The team wonders how these calls affect the 20-position cache lookback.

Which statement is correct?

-   **A.** Each `tool_use` block and each `tool_result` block uses one position.
-   **B.** Tool blocks stop the lookback, so nothing before them can be found.
-   **C.** A run of consecutive blocks of the same tool type uses one position.
-   **D.** Only `tool_result` blocks are counted, because they carry the data.

**E6.40.** An A/B test alternates between two `output_config.format` schema variants on the same conversation thread, assigning a variant per request. Quality metrics are clean; cost per conversation rises sharply.

What is wrong?

-   **A.** Changing `output_config.format` invalidates the cache; give each user one fixed variant.
-   **B.** Compiled grammars are cached for 24 hours from last use, so both variants stay compiled.
-   **C.** Structured output injects an additional system prompt describing the format, which adds input tokens.
-   **D.** Required properties appear first in the output, in schema order, followed by optional ones.

**E6.41.** A long-running consumer agent on `claude-opus-5-6` enables both context-editing strategies and wants to minimise cache churn.

Which statement is correct?

-   **A.** Thinking-block clearing is the main source of cache invalidation and should be disabled.
-   **B.** `clear_at_least` applies to both strategies and should be set on each.
-   **C.** Both strategies invalidate the cache equally, so the trigger should be raised on both.
-   **D.** Tool-result clearing causes the cache cost, so `clear_at_least` belongs there.

## Section 5 — Tools and MCPs

**E6.42.** A consumer endpoint carries 24 tools in its cached prefix, but its logs show that only 8 are ever used.

What is the best way to remove the other 16?

-   **A.** Remove one tool a day, so that the change goes unnoticed.
-   **B.** Remove them together in one release, to rewrite the cache only once.
-   **C.** Keep them, because cached tools cost nothing.
-   **D.** Keep them, but rename them so that the model ignores them.

**E6.43.** (Select TWO) Which two statements about the stateless MCP revision dated 2026-07-28 matter to a high-QPS client?

-   **A.** `server/discover` replaces `initialize`, so there is no handshake per connection.
-   **B.** Per-request `_meta` carries the former session state.
-   **C.** Sampling lets the server call back into the model, saving the client a round trip.
-   **D.** Server log notifications provide progress reporting for long-running tools.
-   **E.** The revision introduces a persistent session identifier that clients should reuse across requests.

**E6.44.** To avoid a round trip in which the model answers in prose instead of calling a tool, a latency-critical endpoint sets `tool_choice: {"type": "any"}` on `claude-opus-5-6`. Every request returns HTTP 400.

What is wrong?

-   **A.** Forced `tool_choice` raises the injected tool-use system prompt from 286 to 406 tokens.
-   **B.** A `tool_choice` change invalidates the message-level cache.
-   **C.** Forced `tool_choice` returns 400 on current models; use `output_config.format`.
-   **D.** Strict tool use validates the arguments but not whether a tool is called at all.

**E6.45.** An MCP search tool returns 40 results with the full text of each document. The agent usually needs two of them. p99 latency and cost both climb steadily across a session.

What is the principal defect?

-   **A.** Context editing can clear old tool results once the trigger is reached.
-   **B.** A consecutive run of `tool_result` blocks counts as one lookback position.
-   **C.** Haiku 5.5 and the other current models have a 1M context window, so the results fit.
-   **D.** The full documents are billed again on every later turn; return short snippets.

**E6.46.** A team wants to auto-approve every tool from one MCP server named `search` and nothing else. Which statement is correct?

-   **A.** `mcp__search__*` works, because the server name is literal; `mcp__*` is ignored.
-   **B.** `allowed_tools=["mcp__*"]` auto-approves every MCP tool and must be narrowed with a deny rule.
-   **C.** Allow rules do not support globs at all, so each tool must be listed by its full name.
-   **D.** `allowed_tools=["*"]` auto-approves every tool, which is the broader form of the same rule.

## Section 6 — Security and Safety

**E6.47.** A mobile app sends the signed-in user’s email address in `metadata.user_id`, and the backend reads that field from its own request log to scope which conversations a support tool may display.

What is wrong?

-   **A.** `metadata.user_id` is capped at 512 characters, and some email addresses will exceed it.
-   **B.** `metadata.user_id` is not authenticated; access must be scoped by the server-side session.
-   **C.** `metadata.user_id` is not a Usage and Cost API grouping dimension, so per-user cost reporting will not work.
-   **D.** The field is echoed in the response, which widens where the email appears.

**E6.48.** To remove a network hop worth about 80 ms, a proposal has the mobile client call the Messages API directly with an API key embedded in the app binary.

What must the reviewer say?

-   **A.** Client-side calls cannot use streaming, so the perceived-latency gain is lost.
-   **B.** Rate limits are enforced per organization, so a mobile fleet will exhaust them.
-   **C.** A key in the app can be extracted and misused, so it must stay on the server.
-   **D.** The `anthropic-workspace-id` header would be set by the client, which breaks cost attribution.

**E6.49.** (Select TWO) A consumer agent summarises web pages the user chooses. Which two are sound defences?

-   **A.** Treat page content as untrusted, and limit the agent with deny rules in code.
-   **B.** Validate structured output against an allow-list before acting on it.
-   **C.** Add a system-prompt instruction that the agent must ignore instructions appearing in fetched content.
-   **D.** Set `output_config.effort: "max"` so the agent reasons carefully about what it reads.
-   **E.** Log the full text of every fetched page for later review.

**E6.50.** On the last days of a billing month, a consumer endpoint running at 20,000 requests per minute begins receiving HTTP 429 on every request. The retry layer backs off and retries, and the endpoint stays down.

What should the endpoint do?

-   **A.** Honour `retry-after` and lengthen the backoff, since the limit resets continuously.
-   **B.** Treat the 429 as a 529 `overloaded_error` and shed load until capacity returns.
-   **C.** Raise `max_retries` so transient throttling is absorbed.
-   **D.** Recognise the spend-cap error code and fail over at once to a non-model path.

## Section 7 — Claude Code

**E6.51.** A CI job runs an Agent SDK session with `permission_mode="bypassPermissions"` and `allowed_tools=["Read", "Grep"]`, on the understanding that only those two tools can run. The session runs `Bash` and writes files.

What is wrong?

-   **A.** `allowed_tools` does not restrict this mode; blocked tools must be named in `disallowed_tools`.
-   **B.** `allowed_tools` entries must be scoped, so the bare names are ignored.
-   **C.** `bypassPermissions` refuses to start outside a recognised sandbox, so the session should not have run at all.
-   **D.** Hooks are not executed in `bypassPermissions` mode, so the job’s guard hook never ran.

**E6.52.** A long-running session is in `auto` permission mode. The application calls `setModel()` to switch to a model that auto mode does not support, then switches the model back a few turns later. Permission prompts now reach the `canUseTool` callback on every call.

What happened?

-   **A.** `auto` mode is unavailable in the Agent SDK and was never active.
-   **B.** The session fell back to `default` mode, and switching the model back does not restore `auto`.
-   **C.** `setModel()` resets all allow rules, so every call now falls through.
-   **D.** The classifier in `auto` mode is itself a model call, and it failed silently on the unsupported model.

## Section 8 — Eval, Testing, and Debugging

**E6.53.** A team’s latency eval records one number per request — total wall-clock time from request to final token — and reports the mean across a 10,000-request run. A change ships that lowers the mean; user complaints about slow first response increase.

What is wrong with the eval?

-   **A.** 10,000 requests is too small a sample for a p99 measurement.
-   **B.** Wall-clock time includes network time, which the eval cannot attribute.
-   **C.** A mean hides the tail; time to first token and output speed must be measured separately at p99.
-   **D.** The eval does not record `usage.speed`, so fast-mode and standard requests are mixed in the same distribution.
