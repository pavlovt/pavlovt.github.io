# Exam 12 — Migration and Modernisation

**53 questions · 120 minutes · closed book · answers in the back**

Every scenario in this exam takes place at **Halyard Systems**, whose production service **Keel** has run on Claude for three years and is now being moved off deprecated models and deprecated API surface ahead of a fixed retirement date. Shadow comparison, dual-running, cutover sequencing, and regression detection run through the whole paper.

This is the capstone of Volume III and the hardest tier. A real migration touches every part of the platform, so this exam draws on all eight domains in combination: a question in the Agents section may turn on a caching fact, and a question in the Applications section may turn on a Claude Code setting. A score here is a depth diagnostic, not a predicted exam result.

Unless a question says otherwise, assume the Claude API (not Bedrock or Google Cloud), that today is **15 December 2026**, and current model pricing with default SDK behaviour.

------------------------------------------------------------------------

## Section 1 — Applications and Integration

**E12.1.** Halyard’s risk register asks what a deprecation notice for a Claude model means in practice.

Which statement is correct?

A. Requests to the model start to fail on the day of the notice. B. The model works until its retirement date, and requests fail after that. C. The model keeps working for ever, but without support. D. Requests are redirected to the newest model on the retirement date.

------------------------------------------------------------------------

**E12.2.** Halyard’s migration pull request changes the model string from `claude-opus-4-5-20251101` to `claude-opus-5-6`, updates the pinned SDK to Python v1.0, and leaves the request builder untouched. The builder sets `temperature=0.2` on every call. CI fails before any request reaches the network.

What is the explanation?

A. The request is sent and returns a 400, and the SDK surfaces it as an API error at response time. B. `temperature=0.2` is silently clamped to the model default, and the CI failure is unrelated. C. `temperature` is accepted on 5.6 but requires a beta header the PR does not add. D. The Python SDK v1.0 removed `temperature`, so passing it raises a `TypeError` locally.

------------------------------------------------------------------------

**E12.3.** Halyard replays a sample of Keel’s production traffic on the candidate model. The answers are compared the next day, and no user ever sees them.

What is the most economical way to run the replay?

A. Through the Message Batches API, which costs half as much. B. In fast mode, so that the comparison can start earlier. C. Through synchronous requests during peak hours, so that the conditions are the same. D. By sending every request to both models three times and keeping the average.

------------------------------------------------------------------------

**E12.4.** Keel’s response formatter has always ended each request with a partial assistant turn containing `{"findings":` so the model continues into valid JSON. After the model string is updated, every request returns a 400.

What is the correct fix?

A. Escape the partial JSON, since unbalanced braces in a prefill are rejected. B. Move the prefill into the system prompt, where prefills are still honoured. C. Remove the prefill, and shape the output with `output_config.format`. D. Add the structured-outputs beta header, which re-enables prefill for JSON use cases.

------------------------------------------------------------------------

**E12.5.** One of Keel’s services ran on Claude Opus 4.6 with a short system prefix, and its breakpoint never produced a cache hit. After the move to Claude Opus 5.6 the same breakpoint works.

What explains the difference?

A. The new model caches every prompt, even without a breakpoint. B. The prefix now reaches the minimum length for caching. C. The old model did not support the system role. D. The new model stores cache entries for ever.

------------------------------------------------------------------------

**E12.6.** *(Select TWO)* Keel’s legacy code sets `output_format` on every request and also enables citations so that support agents can trace each statement to a source record. The migration plan is to “rename `output_format` to `output_config.format` and change nothing else.”

Which TWO statements are correct?

A. `output_format` is deprecated in favour of `output_config.format`. B. `output_config.format` is deprecated in favour of `output_format`, so the rename is backwards. C. `output_config.format` returns a 400 together with citations, so the team must choose. D. Citations are unaffected by structured output and will continue to work after the rename. E. The rename requires `tool_choice: {"type": "any"}` to take effect. F. `output_config.format` is only available on the Batches API.

------------------------------------------------------------------------

**E12.7.** Keel’s model will be retired on 22 January 2027. A manager suggests switching to the new model on the retirement date itself, in order to use the old one for as long as possible.

What is the best advice?

A. Switch well before that date, while the old model is still there to return to. B. Agree, because the old model keeps answering for 60 days after its retirement. C. Agree, because the switch is only a change of name. D. Wait until the first request fails, because that shows the date is final.

------------------------------------------------------------------------

**E12.8.** Halyard runs Keel’s primary region on the Claude API and a secondary region on Amazon Bedrock. The migration plan says: “Once we have confirmed the Claude API retirement date for the deprecated model, we will apply the same cutover date to Bedrock.”

What is wrong?

A. Bedrock does not support deprecated models at all, so the secondary region is already failing. B. Bedrock retirement dates are always later, so the plan is merely conservative and costs nothing. C. Bedrock requires a separate contract amendment before any model change. D. Amazon Bedrock sets its own retirement dates, so its date must be confirmed separately.

------------------------------------------------------------------------

**E12.9.** Halyard has an archive of more than a million old requests and wants to use it to test the candidate model. Most of them are near-copies of a few common request types.

What is the best way to build the test?

A. Replay the whole archive, because a larger test is always better. B. Replay only the newest thousand requests. C. Take a sample that covers every request type, rare ones included. D. Replay only the requests that the old model answered well.

------------------------------------------------------------------------

**E12.10.** During a staged cutover, Halyard adds `inference_geo` to every request so that both the old and the new model honour a data-residency constraint. Requests on the new model succeed; requests still routed to the older model return 400.

What is the correct account?

A. `inference_geo` must be set per organisation in the Console, not per request. B. `inference_geo` returns a 400 on pre-4.6 models, so those routes must be retired first. C. `inference_geo` conflicts with prompt caching, which the old route uses and the new one does not. D. `inference_geo` requires the Batches API, which the old route does not use.

------------------------------------------------------------------------

**E12.11.** Halyard’s capacity plan uses token counts measured on the old model. After the migration the same prompts use noticeably more input tokens, and some answers are cut off.

What should have been done?

A. The prompts should have been translated into a shorter language. B. The old model’s counts should have been halved to be safe. C. Nothing, because token counts are the same on all Claude models. D. The prompts should have been counted again for the new model.

------------------------------------------------------------------------

**E12.12.** Halyard’s change-control document states: “We will pin `claude-opus-5-6` rather than a dated snapshot, accepting that the alias will roll forward to newer snapshots and give us continuous improvements without further PRs.”

What is wrong with this statement?

A. From 4.6 onward a dateless model ID is a fixed snapshot, not a floating alias; it is the pre-4.6 undated strings that floated. B. Dateless IDs are rejected on the Claude API and only accepted on Bedrock. C. Dateless IDs roll forward, but only within a minor version, so the statement is right about aliasing and wrong about scope. D. Dateless IDs are aliases, but they resolve at account creation time, so an existing account stays pinned.

------------------------------------------------------------------------

**E12.13.** During the dual run, Keel sends each user request to the old model and to the new one, and it waits for both before replying. Users complain that the service has become slower.

How should the comparison be set up?

A. Reply with whichever model finishes first. B. Show users both answers and let them choose. C. Reply with the old model’s answer, and call the new one in the background. D. Turn off the old model, so that only one call is needed.

------------------------------------------------------------------------

**E12.14.** *(Select THREE)* Keel is moving from `claude-opus-4-5-20251101` to `claude-opus-5-6`. Which THREE of the following must change in the request path?

A. Non-default `temperature`, `top_p` or `top_k` values must be removed. B. `thinking` with `budget_tokens` must be replaced by `output_config.effort`. C. Forced `tool_choice` (`any` or `tool`) must be replaced by `auto`. D. All `custom_id` fields must be regenerated, since the old namespace is retired with the model. E. The context window must be reduced to 200K, since 1M needs a separate contract. F. Prompt caching must be disabled, since the minimum cacheable prefix rose.

------------------------------------------------------------------------

**E12.15.** Halyard must decide how much production traffic to copy to the new model during the dual run.

Which plan gives the best evidence for a reasonable cost?

A. Copy all traffic from the first minute, so that nothing is missed. B. Start with a small sample, and enlarge it as problems are fixed. C. Copy one request a day, because the models are from the same family. D. Copy traffic only on the last day before the switch.

------------------------------------------------------------------------

**E12.16.** An inventory of Keel’s service mesh finds a rarely used reconciliation job still configured for `claude-opus-4-1-20250805`. The job runs quarterly and last succeeded in July 2026. Its owner says, “It is deprecated but not retired, so we have until its retirement date; I will migrate it in the next quarter’s work.”

What is the correct response?

A. That model retired on 5 August 2026, so the job has been failing since then; this is an incident, not a planned migration. B. The model is deprecated with retirement to be announced, so the owner’s plan is acceptable but should be brought forward. C. The model retires on 22 January 2027 along with the Opus 4.5 snapshot, so the next quarter is too late. D. Quarterly jobs are exempt from retirement schedules provided they ran at least once before the deprecation notice.

------------------------------------------------------------------------

**E12.17.** Keel used to shrink scanned images, because the old model had a low limit on image size. The new model accepts larger images, so an engineer removes that step. Image costs rise sharply.

What is the best response?

A. Accept the cost, because larger images always give better answers. B. Convert the images to text by hand. C. Return to the old model, because the new one charges a fee for each image. D. Keep the shrinking step wherever larger images do not improve results.

------------------------------------------------------------------------

**E12.18.** Halyard’s gradual rollout routes a growing percentage of traffic to the new model while keeping a single shared cached prefix definition in code “so both paths benefit from the same cache.” At 50/50 split, measured cache hit rates on both paths are far below the single-model baseline and total spend is higher than before the rollout began.

What explains this?

A. Cache entries are evicted when hit rate falls below a threshold, which the split triggered. B. A shared prefix definition cannot be cached because it is referenced from two code paths. C. The cache is kept per model, so each path has its own copy and often has to write it again. D. Cache reads count against ITPM during a rollout, so the rate limiter is throttling reads into misses.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E12.19.** Keel’s bulk classification sends prompts of more than 100,000 tokens. Halyard is choosing between Claude Sonnet 5.6 and Claude Haiku 5.5, and notes that Haiku charges more for prompts of this length.

What is the correct conclusion?

A. Sonnet 5.6 is cheaper, because its price does not depend on the length of the prompt. B. Haiku 5.5 is still the cheaper model, so its quality should decide. C. Haiku 5.5 cannot be used, because it rejects prompts of this length. D. The two cost the same at this length, so the choice does not matter.

------------------------------------------------------------------------

**E12.20.** Halyard’s migration board asks which model is the documented recommended replacement for `claude-opus-4-5-20251101`.

A. `claude-opus-5-6` B. `claude-sonnet-5-6`, because the mid-tier model replaces all deprecated models C. `claude-opus-4-6`, because minor-version steps are the documented migration path D. `claude-haiku-5-5`, because the documented path is to re-baseline at the cheapest tier

------------------------------------------------------------------------

**E12.21.** Halyard’s cutover plan includes a line item: “Purchase Priority Tier capacity for Opus 5.6 for the dual-run window, so shadow traffic cannot throttle production.”

What is wrong with it?

A. Priority Tier cannot be combined with the Batches API, which the shadow path uses. B. Priority Tier is billed at a premium that exceeds the cost of the shadow traffic itself. C. Priority Tier is closed to new purchase and excludes Opus 5.6. D. Priority Tier applies per model snapshot, so it would cover only the retiring model.

------------------------------------------------------------------------

**E12.22.** Keel’s old configuration used extended thinking with a fixed `budget_tokens` value. An engineer asks which effort level on the new model equals that number.

What is the right answer?

A. `high`, because it always means the same number of thinking tokens. B. `max`, because any thinking budget needs the highest level. C. None is needed, because `budget_tokens` still works on the new model. D. There is no fixed conversion, so the level has to be found by testing.

------------------------------------------------------------------------

**E12.23.** *(Select TWO)* Which TWO statements about reasoning effort apply to Halyard’s migration?

A. Effort is set at `output_config.effort` and takes `low`, `medium`, `high`, `xhigh`, `max`. B. Effort is set inside `thinking`, replacing `budget_tokens` in place. C. The default is `high` on Fable 5.2, and `medium` on the other three current models. D. The default is `low` everywhere, so an explicit setting is always required. E. A `budget_tokens` value maps deterministically onto an effort level, so the sweep can be skipped. F. Effort can only be set once per conversation at the API level and never varies by request.

------------------------------------------------------------------------

**E12.24.** A Keel summarisation job moves from Claude Haiku 4.5 to Claude Haiku 5.5. Every request reads a 95,000-token cached prefix and adds about 8,000 new tokens. The daily bill is several times higher than the forecast, which was based on Haiku 5.5’s base rates.

What did the forecast miss?

A. The cached prefix counts too, so every request is over 100,000 tokens. B. Haiku 5.5 does not support caching, so the prefix is billed in full. C. Haiku 5.5 bills cached tokens as output. D. Moving between Haiku versions adds a charge for the first month.

------------------------------------------------------------------------

**E12.25.** The Haiku 4.5 → Haiku 5.5 migration above came in roughly four times over budget, and an engineer proposes moving the job to Sonnet 5.6 “because Haiku is clearly not the cheap option any more.”

What is the better first move?

A. Move to Sonnet 5.6, since its flat input rate removes the tiering risk entirely. B. Bring each request below the 100,000-token threshold, which is what caused the overrun. C. Disable prompt caching, since cache reads count toward the threshold and removing them removes the tier. D. Move to the Batches API, where the tiering multiplier does not apply.

------------------------------------------------------------------------

**E12.26.** To save money, Halyard proposes running the regression replay on a cheaper model than the one that will go into production.

What is wrong with this plan?

A. Nothing, because all models of a generation behave in the same way. B. The cheaper model cannot use the Message Batches API. C. The replay would then need a different set of requests. D. The replay would say nothing about the system that will be released.

------------------------------------------------------------------------

**E12.27.** An experimental Keel feature runs on `claude-mythos-preview`, which was deprecated on 9 June 2026. The feature owner asks how long they have.

What is the correct answer?

A. Sixty days from the deprecation notice, so the model retired on 8 August 2026. B. Until 22 January 2027, the next scheduled retirement date. C. No date is set, so migrate now and expect at least 60 days’ notice. D. Preview models are exempt from retirement and can be relied on indefinitely.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E12.28.** Keel’s long-running reconciliation agent passes `compaction_control` to keep its context bounded. The SDK upgrade to Python v1.0 breaks it.

What is the correct migration?

A. Rename it to `output_config.compaction`, which is the v1.0 equivalent. B. Add the compaction beta header, which v1.0 now requires. C. Move the call to the Batches API, where `compaction_control` is still accepted. D. It was removed in v1.0; rebuild on context editing and the memory tool.

------------------------------------------------------------------------

**E12.29.** Halyard runs a migration canary as an agent with `max_budget_usd` set. The team wants to use the reported subtype to decide whether the canary passed.

How should a run that ends with `error_max_budget_usd` be treated?

A. As a pass, because the agent worked until the money ran out. B. As unfinished, showing neither a pass nor a regression. C. As a crash of the new model, so the migration must be stopped. D. As a pass if the spend is exactly equal to the budget.

------------------------------------------------------------------------

**E12.30.** *(Select TWO)* Halyard’s migration dashboard classifies every agent run by `ResultMessage.subtype`. Which TWO are valid values?

A. `success` B. `error_during_execution` C. `error_model_retired` D. `error_cache_miss` E. `error_deprecated_parameter` F. `partial`

------------------------------------------------------------------------

**E12.31.** A Keel agent configured with `max_turns: 10` was expected to terminate quickly during migration testing, but a run with far more than ten exchanges completed normally.

Why?

A. `max_turns` counts only turns in which a tool is called. B. `max_turns` resets whenever the model changes mid-run. C. `max_turns` applies only to subagents, not to the root agent. D. `max_turns` is measured per minute, not per run.

------------------------------------------------------------------------

**E12.32.** During dual-running, Halyard compares the old and new agents only by final output string equality and reports an 87% match rate. A reviewer points out that several of the 13% mismatches are improvements, and several of the 87% matches reached the same answer by different routes — including one case where the new agent skipped a validation tool the old one called.

What should the comparison measure instead?

A. Semantic similarity of the final strings, scored by a model grader, to absorb harmless wording differences. B. Only the mismatches, since matches by definition carry no regression risk. C. Both the output and the trajectory, so that a skipped validation step shows up as a regression. D. Token-level diff distance between old and new outputs, thresholded at a tuned cutoff.

------------------------------------------------------------------------

**E12.33.** Halyard starts 150 subagents to replay 150 independent single requests. The run is slow, and it fills the main agent’s context with short reports.

What is a better design?

A. Start 300 subagents, so that each one has less to do. B. Replay the requests from code or in a batch, without agents. C. Use one subagent that starts the other 149. D. Raise the effort level of the main agent, so that it can manage the reports.

------------------------------------------------------------------------

**E12.34.** A Keel agent that requests structured output repeatedly fails validation on the new model and the run ends. Which `ResultMessage.subtype` identifies this case?

A. `error_max_structured_output_retries` B. `error_during_execution` C. `error_schema_validation` D. `error_max_turns`

------------------------------------------------------------------------

**E12.35.** *(Select TWO)* Halyard wants its dual-run comparison to be reproducible enough that a regression found on Tuesday can be re-examined on Friday. Which TWO measures are both technically valid on current models and actually help?

A. Pin the exact model ID and effort level on both arms. B. Set `temperature: 0` on both arms to remove sampling variance. C. Store every run’s tool calls, arguments and results, so that runs can be compared. D. Set `top_k: 1` on the new arm to force greedy decoding. E. Run both arms through the Batches API, where sampling is disabled. F. Raise effort to `max` on both arms, which removes run-to-run variation.

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E12.36.** Keel’s prompts rely on an assistant prefill to force a fixed preamble, a second prefill to force JSON, and a trailing user reminder of the output rules. On the new model, the prefills are rejected.

What is the correct set of replacements?

A. Move every prefill into the final user turn verbatim, which preserves the behaviour exactly. B. Keep the prefills but mark them as system content, which is still accepted. C. Delete the prefills and accept the loss of output shaping, since there is no replacement. D. Use `output_config.format` for JSON, and the system prompt for the preamble.

------------------------------------------------------------------------

**E12.37.** While rewriting prompts for the new model, Halyard’s team reorders a long-context request that currently reads: output rules, then the analyst question, then 300 source records.

What ordering should they move to, and why?

A. Source records first and the question last, which helps quality and also makes the prefix cacheable. B. Question first, then records, then rules — so the model knows the task before reading. C. Rules first, then records, then question — because rules constrain how records are read. D. Records split into thirds with the question repeated after each — so each third is scored independently.

------------------------------------------------------------------------

**E12.38.** Keel’s migration agent has collected many tool results, and `clear_tool_uses_20250919` runs with its default `keep` setting.

What does the agent see after a clearing?

A. No trace of any earlier tool call. B. All the results, shortened to one line each. C. The three most recent results, and placeholders for the older ones. D. Only the first three results, because they were the most important.

------------------------------------------------------------------------

**E12.39.** Halyard enables both `clear_thinking_20251015` and `clear_tool_uses_20250919` on the migrated agent. Which statement is correct?

A. Only one clearing strategy may be enabled per request. B. When both are enabled, `clear_thinking_20251015` runs first. C. Tool-result clearing always runs first, because it reclaims more context. D. The two strategies are mutually exclusive on 4.7+ models.

------------------------------------------------------------------------

**E12.40.** *(Select TWO)* After the migration PR adds one new tool definition, Keel’s cache hit rate drops to near zero across all traffic, including requests that never use the new tool. Which TWO statements explain or bound this?

A. Tools come first in the hierarchy, so changing them invalidates everything cached after them. B. Invalidation flows messages → system → tools, so adding a tool invalidates nothing before the final user turn. C. Cache lookback considers at most 20 blocks. D. Cache lookback considers at most 4 blocks, matching the breakpoint maximum. E. Tool definitions are matched by name, so adding a tool with a new name cannot affect existing cache entries. F. Cache entries survive tool changes for the remainder of their TTL and then expire normally.

------------------------------------------------------------------------

**E12.41.** Keel’s prompts are ported to the new model unchanged, including a `max_tokens` of 4,096 that was tuned when thinking was off by default. After cutover, a growing share of responses are truncated mid-sentence.

What is the most likely cause?

A. The new model’s `max_tokens` ceiling is lower, so 4,096 is being clamped downward. B. The tokenizer change means the same output text needs fewer tokens, which cannot cause truncation. C. Citations now consume output tokens, which they did not before. D. Thinking is now on by default, and `max_tokens` covers thinking as well as text.

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E12.42.** Keel’s extraction path has always used `tool_choice: {"type": "tool", "name": "emit_record"}` to guarantee a structured call. Every request fails after the model string is updated, and an engineer proposes switching to `tool_choice: {"type": "any"}`.

What is wrong with the proposal, and what should be done instead?

A. Nothing is wrong; `any` is the supported replacement for `tool`. B. `any` is also a forced value and is rejected; use `auto` with strict tools and validate the result in code. C. `any` is accepted but costs 406 tokens of overhead instead of 286, so it should be avoided on cost grounds alone. D. `any` works only when exactly one tool is defined, so the team should reduce the tool set to one.

------------------------------------------------------------------------

**E12.43.** As part of the migration, an engineer also renames several tools and rewrites their schemas. The dual run shows more wrong tool calls on the new model.

What is the problem with this result?

A. The cause is unclear, because two things changed at once. B. Renamed tools are not allowed during a dual run. C. The new model cannot use tools whose names have changed. D. Wrong tool calls are normal and should be ignored.

------------------------------------------------------------------------

**E12.44.** Keel talks to two internal MCP servers. One has been updated to the 2026-07-28 revision and the other has not. What distinguishes the updated server?

A. It maintains a long-lived session that survives client restarts. B. It performs an `initialize` handshake before `server/discover`. C. It is stateless, with `server/discover` replacing the `initialize` handshake. D. It requires clients to pin a protocol version in the transport headers.

------------------------------------------------------------------------

**E12.45.** *(Select TWO)* One of Keel’s MCP servers depends on features deprecated in the 2026-07-28 revision and must be restructured. Which TWO features are deprecated?

A. Sampling B. Logging C. Tool definitions D. Per-request `_meta` E. Error responses F. Resource listing

------------------------------------------------------------------------

**E12.46.** After the MCP upgrade, Halyard’s observability team finds that trace identifiers no longer reach the server. The client previously sent them once during connection setup.

What is the correct fix?

A. Re-establish the session on every request so the setup-time identifier is current. B. Send the trace identifier in each request’s `_meta` field. C. Encode the trace identifier into each tool’s input schema as a required property. D. Move tracing to the transport layer only, since the revision defines no metadata field.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E12.47.** On cutover night, Keel’s dual-run doubles token consumption and the organisation hits its spend cap. The client’s generic 429 handler enters exponential backoff and the queue stalls for an hour. The response bodies all carry `error.details.error_code == "enforced_spend_limit_reached"`.

What should the handler have done?

A. Backed off longer, since spend-limit 429s clear more slowly than rate-limit 429s. B. Honoured the `retry-after` header on these responses rather than using its own schedule. C. Classified 429s by error code and failed fast on this one, which is never retryable. D. Shifted the stalled requests to the Batches API, which is exempt from spend limits.

------------------------------------------------------------------------

**E12.48.** *(Select TWO)* Which TWO controls most reduce the risk of an irreversible mistake during Keel’s cutover?

A. A staged traffic split that rolls back automatically on a measured regression. B. Explicit approval for state-changing actions that only the new path takes. C. Running the new path at `max` effort throughout, so that it is less likely to make mistakes. D. Disabling logging on the new path to avoid duplicating sensitive data across two systems. E. Raising `max_turns` on the new agent so it has room to self-correct. F. Relying on the model’s refusal behaviour to block unsafe actions on the new path.

------------------------------------------------------------------------

**E12.49.** *(Select TWO)* Halyard’s regression replay re-sends archived production requests, some of which contain customer-supplied free text, through the candidate model, and stores both arms’ outputs in a comparison database that the whole engineering team can read.

Which TWO concerns are legitimate and specific to this design?

A. Archived customer text may contain injection payloads that now reach new tools. B. The comparison database widens access to customer content and needs the source’s controls. C. Replaying archived requests is impossible because the Messages API has no idempotency key. D. Batch replay cannot be used for regression testing because results are returned out of order. E. Storing both arms’ outputs doubles token costs, which is a security concern. F. Archived requests cannot be replayed against a different model, because thinking blocks are model-bound.

------------------------------------------------------------------------

**E12.50.** After cutover, Keel’s error rate rises because a small share of responses return `stop_reason: "refusal"` where the old path returned content. The client treats any unexpected stop reason as a 5xx and retries the identical request three times.

What is the correct handling?

A. Stop retrying, classify the refusal, and route those requests to a non-automated path. B. Retry with a longer `max_tokens`, since refusals are usually truncations. C. Retry on the retiring model until its retirement date, since it does not refuse these requests. D. Strip the system prompt and retry, since system instructions are the usual cause.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E12.51.** Halyard wants every Claude Code session working in the Keel repository to know the migration rules: never reintroduce `temperature`, always use `output_config.effort`, and never pin a dated model ID.

Where do these belong?

A. In the settings file’s `permissions.deny` list, as denied parameter names. B. In `CLAUDE.md` at the repository root, which Claude Code loads as project memory. C. In the MCP server configuration, as server-side instructions. D. In the commit template, so they appear in every commit message.

------------------------------------------------------------------------

**E12.52.** To stop anyone running the legacy deployment script during the migration freeze, an engineer adds `Bash(./deploy-legacy.sh:*)` to the deny list. A colleague then adds `Bash(./deploy-legacy.sh --dry-run)` to the allow list in a more specific settings file, so that dry runs remain possible.

What is the result?

A. The more specific settings file wins, so dry runs are permitted. B. Both rules are dropped as conflicting, and the command prompts interactively. C. Dry runs stay blocked, because deny takes precedence; the deny pattern must be narrowed. D. The allow rule applies only to the session that defined it, so dry runs work locally but not in CI.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E12.53.** Halyard’s shadow comparison reports that the candidate model matches the retiring model on 94% of replayed requests. The migration board wants to treat 94% as the go/no-go number.

What is the strongest objection?

A. 94% is too low; a migration should not proceed below 99% agreement. B. Agreement cannot be measured at all across different models, because tokenisation differs. C. The sample is unrepresentative unless it is drawn uniformly at random, which the replay cannot guarantee. D. The old model is not a reference standard; the disagreements must be judged one by one.
