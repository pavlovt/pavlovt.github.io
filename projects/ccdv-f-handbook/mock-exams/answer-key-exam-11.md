# Answer Key: Exam 11

Domain labels below name the **section the question sits in**, not the subject matter it happens to touch. A caching question inside the Agents section is still an Agents question for scoring purposes.

------------------------------------------------------------------------

## Section 1 — Applications and Integration

**E11.1 — C.** *(Applications and Integration)* An answer cut off by its output limit still counts as a successful request, and only `stop_reason` shows what happened. A turns lost data into data that looks valid. B adds a request to learn something the response already states. D silently drops abstracts from the screening.

**E11.2 — A.** *(Applications and Integration)* Haiku 5.5 is priced by prompt length, and cached tokens count toward it. Above the threshold the input, cache and output prices are all higher. B invents a cache limit. C invents a second charge. D invents a trial period.

**E11.3 — B and C.** *(Applications and Integration)* Batch results come back in arbitrary order, and `custom_id` is the only reliable join key, so positional matching will silently mis-assign results across 60,000 rows — the worst kind of defect because the job still “succeeds.” Separately, `max_tokens: 0` is rejected, along with `stream` and `speed`, so the token-count-only subset cannot be expressed this way. A is wrong because 60,000 is under the 100,000-request limit. D confuses the 24-hour *expiry* for an in-flight batch with the 29-day *retention* of results. E is false: batching and caching stack. F is wrong about what expiry means and, in any case, polling is the documented way to learn a batch’s state.

**E11.4 — B.** *(Applications and Integration)* A request may define at most four cache breakpoints; this one defines six, so it is rejected outright. The reasoning behind the design is not silly — finer granularity really would let partial corpus changes preserve more prefix — but it collides with a hard limit, and the fix is to consolidate the three corpus blocks behind one or two breakpoints. A is false (tool definitions are the canonical first cacheable segment). C is false; a breakpoint on the final turn is legitimate. D inverts the documented ordering, which puts stable material first.

**E11.5 — B.** *(Applications and Integration)* The five minutes are counted from the last use, so regular queries keep the entry alive without extra writes. A counts from the wrong moment. C invents a limit on reads. D is wrong because the API has no sessions, and an unused entry does expire.

**E11.6 — D.** *(Applications and Integration)* A 429 carrying `error.details.error_code == "enforced_spend_limit_reached"` is a spend-cap rejection, not a rate-limit rejection. It carries no `retry-after` and is never retryable: no amount of waiting raises the cap. The worker must classify 429s by error code and fail fast on this one, surfacing it so a human can raise the limit. A is wrong because there is no `retry-after` to honour. B invents a clearing cycle that does not exist. C is wrong: spend limits apply to batch traffic too.

**E11.7 — D.** *(Applications and Integration)* Separate images give each panel more usable detail, and the labels let the prompt and the answer refer to them clearly. A adds tokens but leaves the panels mixed. B adds tokens without adding detail. C reduces the reasoning that a difficult image needs.

**E11.8 — C.** *(Applications and Integration)* Maximum output is 128K tokens, so `max_tokens: 200000` is not a valid request regardless of the context window; the extraction has to be decomposed, typically by section with a stable cached prefix. A invents a streaming-specific cap. B invents a Batches API requirement. D is the most tempting distractor because it is almost a real concern — input and output do share the window in the sense that both are accounted for — but it is not what blocks this request. The blocking fact is the flat output ceiling.

**E11.9 — D.** *(Applications and Integration)* The Messages API has no idempotency key. A header containing a UUID is simply an unrecognised header, so the retry is an ordinary second request: billed, executed, and producing a second row. De-duplication must live in the job runner — persist a request fingerprint before dispatch and check it before re-submitting. A is wrong because `custom_id` is a Batches API join key, not a de-duplication token. B and C invent semantics that do not exist.

**E11.10 — B.** *(Applications and Integration)* A batch is limited by the number of requests and by total size, and long texts reach the size limit first. The job should be split by size as well as by count. A, C and D describe rules that do not exist.

**E11.11 — A.** *(Applications and Integration)* `clear_tool_uses_20250919` defaults to a 100,000-token trigger and keeps the 3 most recent tool uses. B invents size-based selection. C inverts recency — keeping the oldest results would discard exactly the context the agent is currently working with. D confuses the context trigger with `max_tokens`, which governs output length and has nothing to do with clearing.

**E11.12 — A and C.** *(Applications and Integration)* `output_config.format` is the first-class structured-output field, and the older `output_format` is deprecated in favour of it; and `output_config.format` is incompatible with citations, so combining the two in one request returns a 400. The team must choose: structured output, or citations with the attribution guarantees they bring. B inverts the deprecation direction. D invents a Batches-only restriction. E is wrong in the most dangerous way — the request fails loudly, it does not silently drop citations. F is wrong twice over, since forced `tool_choice` values are themselves rejected on current models.

**E11.13 — B.** *(Applications and Integration)* A change early in the prompt invalidates everything after it. Reads that did not count became writes that do, and the limit was reached. Such changes should be released at quiet times. A, C and D describe limits that do not work that way.

**E11.14 — C.** *(Applications and Integration)* Caching changes the price and speed of repeated input, not its size. A corpus that is too large has to be reduced, for example by summarising groups of papers and then combining the summaries. A and B confuse the cache with extra space. D is false, because any stable prefix that is long enough can be cached.

**E11.15 — A.** *(Applications and Integration)* With gaps longer than five minutes, the short TTL turns every query into a new write. The 1-hour write costs more once, but each read refreshes the entry, so cheap reads follow for the rest of the day. B looks at a single write instead of all of them. C is wrong because the 1-hour TTL exists for this case. D is wrong because lifetimes do not add up.

**E11.16 — D.** *(Applications and Integration)* Batch results are retained for 29 days. A six-week archival cycle loses them, so archival must run inside the retention window. B confuses retention with the 24-hour processing expiry, which is about how long an in-flight batch may take, not how long results live. C garbles the same two figures. A invents a one-download restriction.

**E11.17 — A, B and D.** *(Applications and Integration)* The 50% batch discount stacks with prompt caching; a batch is capped at 100,000 requests and 256 MB; and results come back in arbitrary order with `custom_id` the only dependable join key. C is false — `stream` is rejected inside a batch, along with `speed` and `max_tokens: 0`. E is false: spend limits still apply. F directly contradicts A and is the single most expensive misconception in this list, because it leads teams to drop caching from batch jobs on the theory that it would be wasted.

**E11.18 — A.** *(Applications and Integration)* With constant switching, every request writes the corpus to the cache again. With two blocks, the corpus is written once per block and then read. B puts changing text first and prevents caching. C is wrong because the entries do not recover. D is impossible, because a request has one effort level.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E11.19 — C.** *(Model Selection and Optimization)* A higher effort level is the simpler step to try first, and Fable 5.2 can then take only the types that still fall short. A pays the highest price for syntheses that are already good. B is false, because Fable 5.2 supports caching. D moves in the wrong direction for a quality problem.

**E11.20 — B.** *(Model Selection and Optimization)* Opus 5.6 is the documented recommended default, and the documented workflow is to establish quality there first and then test whether a cheaper model holds the bar. A inverts that order: starting cheap means you never learn what the achievable ceiling was, so you cannot tell a model limitation from a prompt limitation. C is a reasonable-sounding heuristic but is not the documented default and is expensive at \$8/\$40. D asserts a “mid-tier is default” rule that does not exist.

**E11.21 — B.** *(Model Selection and Optimization)* The long requests are more expensive in two ways, so shortening or splitting them brings the largest saving. A counts requests instead of cost. C is wrong because the tier depends on the length of the prompt. D invents a time-based price.

**E11.22 — D.** *(Model Selection and Optimization)* Priority Tier is closed to new purchase and excludes all current models, so the plan’s foundation does not exist; peak-season throughput has to be managed through batching, caching, and rate-limit headroom instead. A, B and C each describe a plausible-sounding limitation of a capacity product, and each would be a reasonable guess if you had not read the current state of the tier — which is exactly what the question tests.

**E11.23 — A and C.** *(Model Selection and Optimization)* Effort lives at `output_config.effort`, not inside `thinking`, and takes `low`, `medium`, `high`, `xhigh`, `max`; the defaults are `medium` on Opus 5.6, Sonnet 5.6 and Haiku 5.5 and `high` on Fable 5.2. B puts effort in the wrong place, which is the single commonest migration error. D asserts a uniform default. E is wrong and dangerous: `thinking` with `budget_tokens` returns a 400 on 4.7+, it does not downgrade silently. F is wrong — effort levels are recalibrated across models, which is precisely why a sweep is required.

**E11.24 — B.** *(Model Selection and Optimization)* Once quality stops improving, extra reasoning only adds cost and delay. The test should be repeated when the model or the task changes. A and D pay for depth that brought no gain in this test. C gives up a quality improvement that was clearly measured.

**E11.25 — B.** *(Model Selection and Optimization)* Reliable knowledge ends in October 2026 for Opus 5.6 and Sonnet 5.6, and in June 2026 for Fable 5.2 and Haiku 5.5. Anything later — including an internal wiki, which was never in training at all — must be supplied in context. The endpoint supplies none, so the model answers from its priors and describes stale material as current. A asserts continuous training. C mistakes a knowledge gap for a reasoning gap; no amount of effort recovers information the model does not have. D invents a policy distinction that does not explain the symptom.

**E11.26 — C.** *(Model Selection and Optimization)* A multiplier is a share of the model’s own input price. With equal multipliers, the model with the lower input price has the cheaper reads. A confuses speed with price. B forgets the base price. D is wrong because the TTL options are the same on both models.

**E11.27 — A.** *(Model Selection and Optimization)* The cache is keyed per model, so a three-way router maintains three separate copies of the prefix and every route switch is a write rather than a read. With a 300,000-token prefix that is expensive enough to erase the routing saving entirely; the fix is to route at a coarser granularity — batch requests by model, or keep the cached corpus on one model and route only the cheap leaf steps. B invents a prefix-length cap. C inverts the ITPM relationship (reads generally do *not* count) and confuses rate limiting with eviction. D is false: cache reuse of a stable prefix across varying user turns is the entire point of caching.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E11.28 — D.** *(Agents and Workflows)* `max_turns` counts tool-use turns only. A conversation that looks like twenty-one exchanges may contain only a handful of tool calls, so the limit is never reached. This matters in both directions: a team that sets `max_turns` expecting it to bound conversational length will find it ineffective, and a team debugging an `error_max_turns` result should count tool calls, not messages. A, B and C each describe a plausible alternative semantics, and each would lead to a different and wrong tuning decision.

**E11.29 — B.** *(Agents and Workflows)* The check takes place after each response, when its cost is known. A run can therefore end slightly above its budget. A assumes that the cost is known in advance. C ignores the limit. D names a subtype for failures inside the run, and no failure occurred.

**E11.30 — A and B.** *(Agents and Workflows)* The defined subtypes are `success`, `error_max_turns`, `error_max_budget_usd`, `error_during_execution`, and `error_max_structured_output_retries`. C, D, E and F are all plausible-sounding names for conditions that really can occur, but they are not subtypes — a context-window overflow or a rate-limit failure surfaces as `error_during_execution`, and depth and timeout conditions do likewise. Branching on an invented subtype string means the branch never fires and the real error falls through to a default handler.

**E11.31 — C.** *(Agents and Workflows)* Default subagent nesting depth is 3. Orchestrator → triage → per-journal → per-paper is already at the limit; the per-figure spawn would be a fourth level and fails. A names the right default for the wrong dimension — concurrency is 20, and nothing in the scenario says 20 were in flight. B is false; subagents may spawn subagents, up to the depth limit. D confuses turn budget with depth.

**E11.32 — A.** *(Agents and Workflows)* When an agent can reach the right answer by an illegitimate route, outcome-only scoring measures nothing useful: the harness and the reviewers disagree because the harness is blind to *how*. Asserting on the trajectory — which tools were called, in what order, with what arguments — turns the shortcut into a test failure. B treats a correctness-definition problem as a capability problem. C changes the grader but still grades only the output, so the shortcut still scores well. D makes coincidence less likely but does nothing about a systematic shortcut, which is not coincidence at all.

**E11.33 — B.** *(Agents and Workflows)* The Agent SDK allows 20 subagents at the same time by default, so a larger fan-out takes several rounds. For many independent single-step tasks, the Message Batches API is often the better tool. A ignores the default limit. C is wrong because subagents can run in parallel. D invents a rule.

**E11.34 — D.** *(Agents and Workflows)* `compaction_control` was removed from the Python SDK in v1.0. There is no rename and no beta header that restores it; the long-context strategy has to be rebuilt on context editing and, where durable state is needed, the memory tool. A, B and C each offer a cheap fix, and each would send the team hunting for a migration path that does not exist — the recurring hazard when an SDK removes rather than deprecates.

**E11.35 — A and C.** *(Agents and Workflows)* Pinning the exact snapshot ID and effort level removes the two largest sources of behavioural drift — and note that both are also cache keys, so pinning them stabilises cost as well as behaviour. Recording and replaying the full trajectory gives the auditability the reviewer actually wants, which is not bit-identical output but the ability to see and compare what the agent did. B and E are the trap: `temperature` and `top_k` are deprecated on 4.7+ and removed from the Python SDK v1.0, so setting them raises a `TypeError` before a request leaves the process — and even on older models they would not have delivered determinism. D invents a sampling difference in the Batches API. F confuses effort with variance; higher effort is not more deterministic.

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E11.36 — A.** *(Prompt and Context Engineering)* Documents first, question last is the documented ordering, with the docs’ own long-context tests reporting quality gains of up to roughly 30%. It also happens to be the cache-friendly ordering, since the stable documents form a reusable prefix and only the trailing question varies. B is the intuitive ordering and the one most teams ship first. C multiplies cost and discards cross-document synthesis. D puts a short instruction block in front of the cacheable bulk for no benefit.

**E11.37 — C.** *(Prompt and Context Engineering)* When thinking clearing and tool-result clearing are combined, `clear_thinking_20251015` runs first. A is false — the two are designed to be combined. B states the opposite order; the intuition that tool results dominate is often true but does not determine the sequence. D invents threshold-driven ordering.

**E11.38 — A.** *(Prompt and Context Engineering)* This option protects the results of the named tools while older results from other tools are cleared. B protects nothing. C works only until newer results push it out of the kept group. D is wrong because clearing changes the prompt and invalidates the cache, rather than being blocked by it.

**E11.39 — B.** *(Prompt and Context Engineering)* The memory tool, `memory_20250818`, is the mechanism for durable state that outlives a context window and a session. A names a parameter that was removed from the Python SDK in v1.0 and never had that semantics. C confuses a cost optimisation with persistence — a cache TTL is not storage, and the entry is gone on invalidation. D keeps more context within a session but carries nothing across sessions.

**E11.40 — A and D.** *(Prompt and Context Engineering)* Invalidation flows tools → system → messages: a change at any level invalidates everything after it, which is why editing a tool definition destroys the whole cached prefix. Lookback considers at most 20 blocks. B reverses the direction — changing the last user turn is the *normal* case and invalidates nothing before it. C gets the system-prompt case right but is the weaker of the two true-sounding options and is not among the pair being asked for; it is also incomplete, since it omits the tools level that explains the team’s symptom. E conflates the 20-block lookback with the 4-breakpoint maximum. F is false and is a common cause of mysterious cache misses, since tool definitions are matched as serialised content, not by name.

**E11.41 — D.** *(Prompt and Context Engineering)* One change fixes both symptoms, because both have the same cause: the stable bulk is at the end and the varying text is at the front. Moving the corpus to the front with a breakpoint after it makes the prefix reusable across the session’s related questions, and putting the question last matches the documented long-context ordering. A trades away two-thirds of the corpus to buy something reordering gives for free. B improves hygiene without touching either symptom. C caches the one part of the prompt guaranteed to change on every request.

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E11.42 — C.** *(Tools and MCPs)* The 2026-07-28 revision is stateless: `server/discover` replaces the `initialize` handshake, so there is no session to establish or resume. A and D both assume the protocol moved toward more session state, which is the opposite of what happened. B states the change backwards. Note that published connector documentation may still describe the older handshake; where the two disagree, the revision date is what tells you which spec a server implements.

**E11.43 — A.** *(Tools and MCPs)* Per-request metadata belongs in the request’s `_meta` field. This follows directly from statelessness: with no session, there is nowhere to negotiate metadata once and reuse it, so anything per-request must travel with the request. B and C both assume a session-scoped negotiation the revision removed. D is wrong because the protocol does define a metadata field, and relying on transport headers would make metadata invisible to the protocol layer.

**E11.44 — A and B.** *(Tools and MCPs)* Sampling and logging are deprecated in the 2026-07-28 revision. C, D, E and F are core protocol surface that remains. Sampling is the one teams most often depend on without noticing, because it is what lets a server ask the client to run a completion — a server written around it needs restructuring, not a flag.

**E11.45 — A.** *(Tools and MCPs)* Tools that overlap make the choice harder, and one well-described tool removes the choice completely. B makes the two even harder to tell apart. C adds another decision and another call. D takes away the information the agent uses to choose.

**E11.46 — D.** *(Tools and MCPs)* Forced tool use is gone on current models; the replacement is `tool_choice: {"type": "auto"}` with strict tool definitions, plus a prompt that states when the tool must be called. Because the model may still answer without calling the tool, the client should validate. A invents a beta header. B invents a naming rule. C is the trap: `any` is a forced value too and fails for the same reason as `tool`.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E11.47 — C.** *(Security and Safety)* The structural fix is to treat retrieved text as untrusted data rather than as instructions, and to put an authorisation boundary in front of state-changing tools so that a hijacked turn cannot send mail or overwrite a report on its own authority. A is worth doing but is a prompt-level control against a prompt-level attack, and it fails the moment an injection is more persuasive than the instruction. B does not change the attack surface. D is brittle filtering that both over-blocks legitimate scientific text and under-blocks any injection phrased as a statement.

**E11.48 — A and B.** *(Security and Safety)* Least-privilege tools and human approval for irreversible or outbound actions both reduce blast radius regardless of whether the injection succeeds — that is what makes them structural rather than probabilistic. C relies on a positional heuristic that does not hold. D is unsupported and would degrade the agent’s actual work. E increases exposure rather than reducing it. F makes the model the security boundary, which is exactly the thing an injection is designed to defeat.

**E11.49 — B.** *(Security and Safety)* A filename emitted as free-form model output is an unverified claim about provenance, and attribution errors in a research product are a correctness failure, not a formatting one. The citations mechanism binds a quoted span to the document block it was drawn from, so the link is produced by the system rather than asserted by the model. A changes the data type of an unverified field. C destroys the product. D adds a second unverified step and compounds the problem.

**E11.50 — D.** *(Security and Safety)* A `refusal` stop reason is a decision, not a transport failure; an identical retry produces the same outcome while costing three times as much and delaying the user. The client should classify the refusal from its stop details and route to a non-automated path. A misreads refusal as truncation. B treats refusal as noise and encourages model-shopping around a safety decision. C is both ineffective and likely to break the request in other ways.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E11.51 — A.** *(Claude Code)* `CLAUDE.md` at the project root is Claude Code’s project memory and is the right home for conventions every session should follow. B confuses permissions with conventions — the allow list governs what may run, not how code should be written. C puts guidance where it is read only if that file happens to be opened. D adds a network dependency for static text.

**E11.52 — C.** *(Claude Code)* Deny takes precedence over allow, and allow cannot carve an exception out of a deny rule, so the command stays blocked no matter which settings file the allow entry lives in. The fix is to narrow the deny rule itself. A applies file-precedence reasoning that is real for merging settings but does not override the deny-wins rule. B invents a syntax error. D invents an interactive fallback that would defeat the purpose of a deny rule.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E11.53 — D.** *(Eval, Testing, and Debugging)* When expert disagreement is stable, it is signal about the task, not noise in the labels, and a single accuracy number against one expert measures agreement with that expert rather than correctness. Establishing inter-rater agreement first tells you the ceiling any model could reach; scoring against consensus where one exists and reporting the contested subset separately keeps the two questions apart. A discards the information that the task is contested and fixes the number at one rater’s idiosyncrasies. B throws away the only grounded judgements available and substitutes a grader with its own unmeasured bias. C removes the human reference entirely, leaving a metric that can rise while quality falls.

------------------------------------------------------------------------

## Scoring by domain

  Domain                             Questions         Items
  ---------------------------------- ----------------- --------
  Applications and Integration       E11.1 – E11.18    18
  Model Selection and Optimization   E11.19 – E11.27   9
  Agents and Workflows               E11.28 – E11.35   8
  Prompt and Context Engineering     E11.36 – E11.41   6
  Tools and MCPs                     E11.42 – E11.46   5
  Security and Safety                E11.47 – E11.50   4
  Claude Code                        E11.51 – E11.52   2
  Eval, Testing, and Debugging       E11.53            1
  **Total**                                            **53**

Multiple-response items (E11.3, E11.12, E11.17, E11.23, E11.30, E11.35, E11.40, E11.44, E11.48) score only on a fully correct selection. A well-prepared candidate should expect 50–60% on this tier; treat each domain row where you fall below half as the next thing to read, not as a prediction.
