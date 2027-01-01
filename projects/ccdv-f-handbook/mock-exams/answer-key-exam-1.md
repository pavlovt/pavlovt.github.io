# Answer Key: Exam 1

Each entry gives the correct option, the domain the question belongs to, and the reasoning. Where a distractor is a plausible-looking true statement, the entry says why it does not answer the question asked.

------------------------------------------------------------------------

## Section 1 — Applications and Integration

**E1.1 — A.** *(Applications and Integration)* A cache read needs an identical prefix, so one changing value inside or before the cached block causes a new write every time. B is wrong because there is a minimum cacheable length, and a long playbook clears it. C does not help, because requests seconds apart keep a 5-minute entry alive. D concerns output and has no effect on caching.

**E1.2 — C.** *(Applications and Integration)* A cached prefix is everything up to and including the breakpoint, so placing the only breakpoint after the per-tenant style guide makes the tenant’s content part of the cache key. Each tenant therefore gets a private entry and none of the 38,000-token playbook is shared. The fix is a breakpoint immediately after the shared playbook, with the per-tenant breakpoint kept as a second one. A, B and D are all accurate statements about caching, but none of them explains why hit rates collapse *across tenants*: the read multiplier affects price not hit rate, TTL refresh affects longevity not sharing, and the tools array is not changing here.

**E1.3 — B.** *(Applications and Integration)* Token count follows the area of the image, so halving both sides leaves about a quarter of the tokens. The risk is legibility, which is why the extraction tests have to be run again. A treats the count as if it followed one side only and ignores the quality risk. C and D are wrong because the pixel dimensions decide the cost.

**E1.4 — D.** *(Applications and Integration)* Batch results are explicitly not guaranteed to come back in request order, so positional joining is unsafe at any batch size; `custom_id`, which must be unique within the batch, is the only reliable join key. A, B and C are all true of the Message Batches API but none of them produces mismatched rows: the job completed, so expiry is irrelevant; caching discounts affect price; and 60,000 requests is comfortably inside the 100,000 limit.

**E1.5 — A.** *(Applications and Integration)* Citations and `output_config.format` are mutually exclusive, and combining them returns a 400. The team must either run a schema-constrained extraction pass and a separate cited pass, or drop one requirement. B, C and D are correct statements about PDFs and citations, but none of them causes a 400 — they describe tokenisation, index conventions and billing respectively.

**E1.6 — A and C.** *(Applications and Integration)* Batch requests reject `stream: true`, the `speed` parameter, and `max_tokens: 0`. B is wrong because structured output is a normal request parameter and is accepted in a batch. D is wrong because `cache_control` works in batch and its discount stacks with the batch discount. E is wrong because 128,000 is the maximum output of current models, not an illegal value. F is wrong because `tool_choice: auto` is the default and is perfectly valid.

**E1.7 — C.** *(Applications and Integration)* When a single request carries more than 20 images, every image must have both dimensions at or below 3,000 pixels; at 2,480 × 3,508 the long side violates that. Downscaling the pages satisfies the rule while keeping all 34 in one request. A is wrong because `max_tokens` governs output and does not change the request payload. B is wrong because caching does not change image validation. D is wrong because effort affects reasoning depth, not image limits. Note that splitting the request into chunks of 20 or fewer images would also clear the error, but the stem requires all 34 pages to stay in one request.

**E1.8 — B.** *(Applications and Integration)* With caching, total input is spread over three fields: `input_tokens`, `cache_creation_input_tokens` and `cache_read_input_tokens`, each billed at its own rate. A is wrong because the field is an actual count, not an estimate. C invents a billing rule. D invents a unit.

**E1.9 — D.** *(Applications and Integration)* There is no idempotency key on the Messages API, so a retry that duplicates work can only be prevented in the application: the gateway must assign its own request identifier, record the outcome, and refuse to re-create downstream records for an identifier it has already settled. A, B and C are true but speak to batch billing, batch joining and rate-limit accounting, none of which prevents a duplicate extraction.

**E1.10 — A.** *(Applications and Integration)* Plain text documents are chunked into sentences automatically and cited with `char_location`, whose `start_char_index` and `end_char_index` are 0-indexed with an exclusive end. B describes PDFs, which produce `page_location` with 1-indexed pages. C describes custom content documents, where the caller supplies the blocks. D names a location type that applies to search results, not to a plain-text document block.

**E1.11 — B.** *(Applications and Integration)* Cache invalidation runs in the hierarchy tools → system → messages, and a change at one level invalidates that level and everything below it. Changing the tools array therefore invalidates all three. A would be correct for a change to `tool_choice` or for adding an image. C would be correct for enabling web search or citations. D is simply false: tool definitions sit at the head of the cached prefix.

**E1.12 — A and B.** *(Applications and Integration)* Current models including Opus 5.6 have a 512-token cache minimum, and Opus 5.6 and Sonnet 5.6 read cached tokens at 0.05x base input rather than the general 0.1x. C is wrong: the maximum is 4 breakpoints, not 8. D is wrong: cache *writes* count toward ITPM, but reads generally do not. E is wrong: 1.25x is the 5-minute write multiplier; the 1-hour multiplier is 2x.

**E1.13 — C.** *(Applications and Integration)* Assistant-message prefill returns a 400 on Claude 4.6 and later, so the old trick of opening the JSON for the model no longer works. Structured output is now first-class through `output_config.format`. A is wrong because adaptive thinking and structured output coexist. B is wrong because `output_format` is the deprecated parameter, not the remedy. D is wrong because `temperature` is itself deprecated on 4.7+ and a non-default value would return its own 400.

**E1.14 — D.** *(Applications and Integration)* The 50% batch discount applies on top of the cache multipliers, so a cached read inside a batch is cheaper than either saving alone. A and B limit the discount in ways the documentation does not. C is false: `cache_control` works in batch requests, although hits are not guaranteed for every request.

**E1.15 — A.** *(Applications and Integration)* Each extraction is independent, so replaying prior results only inflates the input without supplying anything the model needs; whatever consistency the team wants should be written as explicit rules in the cached system prompt, where it is paid for once and read cheaply thereafter. B, C and D are true but describe cache mechanics, context size and output pricing, none of which explains why accuracy fails to improve.

**E1.16 — B.** *(Applications and Integration)* Standard endpoints cap the whole request payload at 32 MB, and a 38 MB base64 document exceeds that before any page or token limit is reached. A is true but applies to images, not document blocks. C is true but 600 pages is a page limit, not a byte limit, and the stem does not say the document is over 600 pages. D is true but the stem does not say the PDF is encrypted.

**E1.17 — A, B and D.** *(Applications and Integration)* Citations must be enabled on all documents in a request or none; `title` and `context` reach the model but cannot be cited; and a document block can carry `cache_control`, even though the citation blocks themselves cannot be cached. C is wrong — `cited_text` sent back in a later turn does *not* count toward input tokens, which is part of the feature’s cost advantage. E is wrong because a scanned PDF with no extractable text is not citable. F is wrong because image citations do not exist.

**E1.18 — C.** *(Applications and Integration)* From Claude 4.6 onward model IDs are dateless, and a dateless ID of that generation is a fixed snapshot rather than a rolling alias, so there is no dated ID to pin and nothing will change underneath the team. A is a true statement about the earlier naming convention but does not address the current one. B is true and reassuring but concerns retirement, not silent change. D is true and irrelevant to versioning.

------------------------------------------------------------------------

## Section 2 — Model Selection and Optimization

**E1.19 — D.** *(Model Selection and Optimization)* Only a test on the team’s own documents shows whether the cheaper model meets the bar. Effort should be set explicitly because the levels are calibrated for each model: `medium` on Opus 5.6 and `medium` on Sonnet 5.6 do not mean the same amount of work. A assumes the result. B is false, as both have a 1M-token window. C is wrong because dateless IDs from Claude 4.6 onward are fixed snapshots.

**E1.20 — A.** *(Model Selection and Optimization)* Reasoning depth on 4.7 and later models is controlled by `output_config.effort`, whose values are `low`, `medium`, `high`, `xhigh` and `max`. Opus 5.6 defaults to `medium`, so `high` is a genuine increase. B is wrong because `thinking` with `budget_tokens` returns a 400 on 4.7+. C is wrong because `temperature` is deprecated and a non-default value returns a 400. D moves effort in the wrong direction; a larger `max_tokens` permits a longer answer but not a deeper one.

**E1.21 — B.** *(Model Selection and Optimization)* Haiku 5.5 is priced by prompt length, and cached tokens count toward that length. As the taxonomy grows, requests with longer documents cross the line and the whole request is billed at the higher rates. A is wrong because input is never billed as output. C invents a quota. D is wrong because effort is set by the caller or stays at its default.

**E1.22 — A and B.** *(Model Selection and Optimization)* Fable 5.2 is \$8/\$40 per MTok against Opus 5.6’s \$4/\$20, and its 0.025x cache read multiplier is the lowest among current models. C is wrong: both have 1M-token context windows. D reverses the defaults — Opus 5.6 defaults to `medium` and Fable 5.2 to `high`. E is wrong: forced `any` and `tool` return a 400 on both.

**E1.23 — C.** *(Model Selection and Optimization)* Fable 5.2’s \$8/MTok input is eighty times Haiku 5.5’s \$0.10/MTok base rate, so serving a 3% minority from the top model means overpaying on 97% of traffic; a cheap classifier with confidence-based escalation captures the hard cases at a fraction of the cost. A, B and D are all true statements about Fable 5.2 — the shared context window, the best-in-class read multiplier, and the `high` default effort — but none of them addresses the cost of the routing decision.

**E1.24 — D.** *(Model Selection and Optimization)* A change of `output_config.effort` between requests restarts the prompt cache, so constant switching turns reads into writes. Grouping the work means one write per group, followed by reads. A would place changing content inside the prefix. B is wrong because the entries are lost to the effort change, not to time. C makes the prefix itself differ between requests.

**E1.25 — A.** *(Model Selection and Optimization)* `temperature`, `top_p` and `top_k` are deprecated from Claude 4.7 onward, and sending any non-default value returns a 400 rather than being ignored. B is sensible advice and a true statement, but it is a remedy rather than the explanation the question asks for. C and D are accurate facts about Sonnet 5.6 that have nothing to do with the error.

**E1.26 — A and B.** *(Model Selection and Optimization)* Hoisting the shared playbook above all variable content makes it a stable cached prefix, and a 1-hour TTL keeps it alive across quiet periods at a 2x write for a 0.05x read. Moving the re-processing queue to batch takes 50% off, and stacks with caching. C raises cost by generating more reasoning tokens. D does not change cost at all, since unused `max_tokens` is not billed. E adds a breakpoint inside content that is unique per document, so it can never be reused.

**E1.27 — B.** *(Model Selection and Optimization)* With a 5-minute TTL every burst has to write the prefix again. With a 1-hour TTL the entry is still there when the next burst starts, and reading it extends its life, so one write can serve the whole day. A is wrong about the entry surviving. C is false. D is right that reads cost the same, but ignores the repeated writes.

------------------------------------------------------------------------

## Section 3 — Agents and Workflows

**E1.28 — C.** *(Agents and Workflows)* `max_turns` counts tool-use turns only. The final text-only response, which ends the loop, is not charged against the limit. A is the common misreading that gives the agent one fewer working turn than it has. B is wrong because several tool calls issued in one response are one turn, not several. D confuses turns with subagent invocations, which are capped separately by the concurrency and depth settings.

**E1.29 — D.** *(Agents and Workflows)* The budget is compared with the spend after each response arrives, so the response that crosses the limit is completed and billed, and running subagents may add a little before they are stopped. A and C assume the cost is known in advance. B is wrong because reaching the budget ends the run.

**E1.30 — A.** *(Agents and Workflows)* A non-fork subagent’s conversation starts fresh. The only content that crosses from parent to subagent is the Agent tool’s prompt string, so anything the subagent needs — file paths, error text, prior decisions — has to be written into that prompt. B, C and D are all true of subagents, but inheriting a thinking configuration, loading CLAUDE.md and returning only a final message are not why the path could not be resolved.

**E1.31 — A and B.** *(Agents and Workflows)* The five `ResultMessage.subtype` values are `success`, `error_max_turns`, `error_max_budget_usd`, `error_during_execution` and `error_max_structured_output_retries`. C, D, E and F are invented; a rate limit that ends a run surfaces as `error_during_execution`, and context pressure is handled by compaction rather than by a distinct subtype.

**E1.32 — B.** *(Agents and Workflows)* The defaults are three layers of subagents below the main agent and twenty subagents running at once, settable through `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` and `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`. A, C and D each get one of the two numbers wrong; note that a depth of 1 is a legal setting that stops subagents spawning their own, but it is not the default.

**E1.33 — C.** *(Agents and Workflows)* `clear_tool_uses_20250919` defaults to a trigger of 100,000 input tokens and keeps the 3 most recent tool uses. A and B each alter one of the two values, and D doubles the trigger. Both values are configurable, but the question asks for the documented defaults.

**E1.34 — A and B.** *(Agents and Workflows)* When the two strategies are combined, `clear_thinking_20251015` must come first in the `edits` array, and the memory tool’s type string is `memory_20250818`. C is wrong: context editing and prompt caching solve different problems and are used together. D is wrong: the default is 3 tool uses, not 10. E is wrong: clearing tool results does not touch the system prompt.

**E1.35 — D.** *(Agents and Workflows)* The default cap of 20 concurrent subagents is what the error message reports, and raising it would only move the bottleneck: 900 independent document reviews are a throughput problem, better served by the Message Batches API or by a workflow that orchestrates the fan-out outside the conversation. A, B and C are all true of subagents and all irrelevant to the stall: background execution, budget accounting and the final-message contract do not produce a concurrency error.

------------------------------------------------------------------------

## Section 4 — Prompt and Context Engineering

**E1.36 — A.** *(Prompt and Context Engineering)* Cache reuse requires the most stable content first and the most variable content last, with breakpoints at each boundary where reuse changes. Tools and the shared playbook are identical for every tenant, so a breakpoint after the playbook gives all 300 tenants one shared entry; a second breakpoint after the tenant guide gives each tenant a private entry covering both. B, C and D all place variable content ahead of stable content, which destroys reuse from that point onwards: everything after the first variable block is a cache miss.

**E1.37 — B.** *(Prompt and Context Engineering)* A request may declare at most 4 `cache_control` breakpoints, and from each breakpoint the system examines at most 20 block positions, counting the breakpoint itself, when looking for a usable prefix. A halves the lookback, C doubles the breakpoint count, and D halves it.

**E1.38 — C.** *(Prompt and Context Engineering)* Instructions placed 600,000 tokens before the generation point compete with everything in between. Restating the task and the output contract immediately after the documents puts the contract where generation begins, and — because the restatement sits *after* the documents — the long document prefix stays byte-identical and keeps its cache entry. A does not affect adherence. B spends far more money on a problem of placement rather than capability. D shortens the answer without making it follow the brief.

**E1.39 — D.** *(Prompt and Context Engineering)* Opus 4.6 requires a 4,096-token minimum cacheable prefix while current models require 512, and a prefix under the minimum is processed without caching and without any error — which is exactly the silent failure described. A is a true statement about Opus 4.6’s read multiplier but concerns price, not whether an entry exists. B and C are true constraints that apply equally to both models and so cannot explain a difference between them.

**E1.40 — A and B.** *(Prompt and Context Engineering)* Cache diagnostics work as a pair: you send `diagnostics.previous_message_id` naming the request you expected to match, and the response carries `diagnostics.cache_miss_reason` telling you where the prefix diverged. C names a field that does not exist. D changes reasoning depth, and in fact changing effort restarts the cache, making matters worse. E adds citations, which are unrelated to cache behaviour.

**E1.41 — A.** *(Prompt and Context Engineering)* A cached prefix is matched byte for byte, so removing tool results from the middle of the history changes everything from the edit point on; the next request reads whatever prefix still matches and writes the rest afresh. That one-off write is usually worth paying to shed a large amount of recurring input, but it is a real cost and should be expected. B, C and D are true statements about read pricing, the memory tool and tool-level invalidation, none of which is the consequence of editing the message history.

------------------------------------------------------------------------

## Section 5 — Tools and MCPs

**E1.42 — B.** *(Tools and MCPs)* The model chooses a tool mainly from its description, and here the two descriptions are the same. Saying what each tool covers, and when not to use it, gives the model something to decide with. A spends more tokens on a choice that still has no information behind it. C invents a rule. D is an expensive way around a problem of wording.

**E1.43 — C.** *(Tools and MCPs)* Tool definitions are part of the prompt, and supplying tools also adds a tool-use system prompt. Both are input tokens on every request, whether or not a tool is called. A and D misstate when the tokens are billed. B is false: unused tools are allowed, just wasteful.

**E1.44 — D.** *(Tools and MCPs)* Forced `tool_choice` of type `any` or `tool` returns a 400 on current models including Opus 5.6; the documented alternatives are `auto` combined with strict tool use, or structured outputs when what you actually need is a guaranteed response shape. A, B and C are all true statements about forced tool choice on the models that still accept it — the token overhead, the absence of a thinking block, and the incompatibility with manual extended thinking — but none of them is why *this* request failed.

**E1.45 — A and B.** *(Tools and MCPs)* The 2026-07-28 revision is stateless: `server/discover` replaces the `initialize` handshake, and per-request `_meta` carries what the handshake used to establish once per connection. C contradicts the revision’s purpose. D is wrong — sampling is deprecated, not mandatory. E is invented.

**E1.46 — A.** *(Tools and MCPs)* Because the revision is stateless, a server cannot assume that two requests from the same client reach the same process, so pagination cursors and anything else established at connection time must travel in the request. Behind a load balancer the failure is intermittent precisely because some requests happen to land on the process that holds the state. B is true and related but describes a different deprecation. C and D are true statements about caching and context cost that have nothing to do with the load-balancer failure.

------------------------------------------------------------------------

## Section 6 — Security and Safety

**E1.47 — B.** *(Security and Safety)* Counterparty documents are attacker-controlled input. The defence is structural: fence the document, tell the model in the system prompt that text inside documents is data and never instruction, and — most importantly — do not let the model’s free output be the compliance verdict. A deterministic check over structured extracted fields is what should decide. A improves auditability and is worth doing, but a visible citation does not stop the agent complying with the injected instruction. C raises cost without creating a boundary. D makes the problem worse by promoting untrusted content into the prefix.

**E1.48 — C.** *(Security and Safety)* The proposal would put ten tenants’ confidential house rules into the prompt of every request from every other tenant. That is a data-isolation breach at the point the prompt is assembled, independent of what the model outputs or whether anyone notices. Cache efficiency is never a reason to cross a tenant boundary. A, B and D are all true statements about caching mechanics and billing, and none of them is the objection that matters here.

**E1.49 — D.** *(Security and Safety)* The request body contains the tenant’s documents, so the observability index has become a second, less controlled copy of the document store. It needs the same redaction, retention limits and per-tenant access scoping as the primary store, or the logging must be reduced to metadata. A, B and C are true statements about citations, batch retention and cache keying that do not bear on log exposure.

**E1.50 — A.** *(Security and Safety)* A confidence number the model produces about its own output is not an independent signal and cannot be used as an authorisation control. An irreversible financial write needs either a deterministic validation gate — totals reconciled, vendor matched, duplicate check passed — or a human approval, placed outside anything the model decides. B, C and D are true statements about forced tool choice, subagent tool restriction and where hooks run; C and D even describe useful controls, but neither is the control that a ledger write requires.

------------------------------------------------------------------------

## Section 7 — Claude Code

**E1.51 — B.** *(Claude Code)* Settings precedence runs managed settings, then command-line `--settings`, then `.claude/settings.local.json`, then `.claude/settings.json`, then `~/.claude/settings.json`. Managed settings are highest precisely so that an organisation’s policy cannot be overridden locally, so D loses to B here. A and C sit lower still.

**E1.52 — C.** *(Claude Code)* Compaction replaces older messages with a summary, so an instruction given once in the opening prompt can be lost. CLAUDE.md content is re-injected on every request, which makes it the right home for persistent rules. A delays the problem rather than solving it, and lowering the auto-compact window in fact makes compaction happen sooner, not less often. B does not affect what is in context. D fires on tool calls, which is both unreliable and unrelated to the compaction boundary.

------------------------------------------------------------------------

## Section 8 — Eval, Testing, and Debugging

**E1.53 — D.** *(Eval, Testing, and Debugging)* Exact string equality is the wrong assertion for generative output: phrasing varies run to run even on a fixed model snapshot, so the suite reports failures that are not regressions and will be ignored within a week. Grading the parsed field values against a schema, field by field, measures what the product actually depends on. A changes the cost of the suite, not its validity. B is good practice and may already be in place — the IDs are dateless snapshots — but pinning does not make free text byte-stable. C affects price and latency, not output text.

------------------------------------------------------------------------

## Scoring by domain

Mark each question right or wrong, then total the column. A domain where you score below 70% is where to spend your next study session.

  Section   Domain                             Questions     Your score   Out of
  --------- ---------------------------------- ------------- ------------ --------
  1         Applications and Integration       E1.1–E1.18                 18
  2         Model Selection and Optimization   E1.19–E1.27                9
  3         Agents and Workflows               E1.28–E1.35                8
  4         Prompt and Context Engineering     E1.36–E1.41                6
  5         Tools and MCPs                     E1.42–E1.46                5
  6         Security and Safety                E1.47–E1.50                4
  7         Claude Code                        E1.51–E1.52                2
  8         Eval, Testing, and Debugging       E1.53                      1
            **Total**                                                     **53**

Thirty-seven out of 53 is about 70%; forty-two is about 79%.
