# Part Nine. Evaluation, Observability, and Debugging

Suppose somebody asks you whether your service is fast.

A unit test could not tell you. A unit test is exact: the same input, the same output, pass or fail, identical on every run. Response time is not like that. One request takes forty milliseconds and the next takes two hundred. An assertion on one exact number would reject good builds; giving up and saying that speed cannot be tested means you learn about a slow release from your customers. So you do what every performance engineer does. You send many realistic requests, you look at the spread and not at one value, and you compare release with release. The quality of a model's answers is a quantity of exactly that kind.

Every part of this book came back to one verb: measure. This part shows how to build practical evaluations, production visibility and repeatable debugging across any model or agent.

## Why unit tests break and what stays deterministic

Classic unit tests expect one exact output per input. Against a language model that legitimately phrases summaries differently across runs, exact string tests either flake constantly or pass weak results silently.

Replace exact matching on model behavior with statistical evaluation: run many realistic examples, score each against clear criteria, and track rates over time. "Eighty eight percent correct on this build, down from ninety three on the last one" communicates far more than a green checkmark.

Keep classic deterministic unit tests right where they belong: around the model. Prompt assembly, schema parsing, retries, permission gates, tool validation, truncation guards and fallback routing behave identically every run and deserve fast, deterministic unit tests executing in milliseconds.

## Define success bars before tuning

Most teams write a prompt, poke four pet examples, smile and ship. Write measurable goals across multiple dimensions before tuning a single word: content accuracy, consistency across paraphrases, schema validity, safety boundaries, tone, latency percentiles and unit cost per successful task. Optimizing only one metric quietly breaks the rest.

## Messy datasets and the holdout you do not look at

An evaluation dataset made only of polite, clean textbook inputs produces gorgeous numbers right up to launch day. Pull examples from real anonymized traffic, domain experts' gnarliest edge cases and every production failure that ever escaped. Generated synthetic cases help expand coverage, though always inspect them because generated inputs tend to look overly polite and homogeneous. Oversample rare critical groups such as requests to delete an account or reports of a security problem so one fluke case never skews percentages wildly.

When you measure a system that raises alarms, such as a bot that warns about risky database migrations, the cases where it should stay silent matter as much as the cases where it should speak. You will hear that example in full near the end of this part.

Always split your collection in two: a development set you inspect and iterate against daily, and a holdout set that stays closed and is run rarely, to measure honest generalization. If you inspect failures in the holdout set and tune your prompt on them, it stops being a holdout and becomes training data.

## Five judge tiers and trustworthy model judges

Pick the simplest judge that genuinely measures what matters. First is exact match for fixed labels, dates and identifiers: instant, free and infallible. Second is programmatic checks for schema validity, length bounds, required tokens and passing code tests. Third is embedding similarity against reference answers, used carefully because "this call is safe to retry" and "this call is not safe to retry" look nearly identical in meaning space. Fourth is a language model acting as judge for faithfulness, tone and nuanced rubrics. Fifth is human review for high stakes launches, subjective taste and calibrating model judges.

Model judges work remarkably well under six rules. Give the judge crisp criteria, a yes or no question or a short rubric, and never "is this good". Ask for a fixed, structured verdict that you can average. Ask for the reasoning before the verdict, so that the judge thinks first and does not justify afterwards. Prefer a judge from a different model family than the one that wrote the answer, so that it is not partial to its own phrasing. Calibrate it against fifty items that people have graded before you trust it. And watch for length bias, because model judges consistently flatter the longer and more elaborate answer.

## Evaluating coding agents on real repositories

Grading an autonomous coding agent takes more discipline than grading a summary, because one lucky run hides wild variance.

Build a compact internal benchmark of twenty or thirty historical bugs or small features from your own repository. Pin each task to its exact starting commit inside a clean reproducible container, supply only the issue text and snapshot without future fixes, and grade automatically using a hidden test suite the agent cannot see or edit.

Run each task multiple times and record both pass rate across single attempts and the odds that at least one of k attempts succeeds, commonly called pass at k. A big gap between one shot reliability and five shot luck signals fragility before users feel it. Separate infrastructure failures, like broken package mirrors or container timeouts, from genuine agent failures so you fix the right system.

## How big is a real difference?

A team lead is shown two numbers. The old prompt scores seventy eight percent on the evaluation set, and the new one scores eighty two. The developer wants to ship. Should you?

It depends on something that almost nobody measures, which is how much the score moves when nothing changes. Run the old prompt on the same set four times. If you get seventy six, eighty, seventy seven and seventy nine, then four points is noise, the same noise as a benchmark that reports a different time on every run, and the new prompt has shown nothing yet.

The size of the set matters just as much. With forty cases, each case is two and a half points. A jump from seventy eight to eighty three is two cases, and two cases can flip because of one ambiguous label. With forty cases you can see a large effect and you cannot see a small one. To trust a difference of four points you need several hundred cases, or several runs of each case.

So agree on the rule before anybody looks at a result. Run the baseline twice and write down how far apart the runs are. Call a change an improvement only when it beats the baseline by clearly more than that. When it is close, do not argue about the total. Look at the cases that changed. Which ones went from wrong to right, and which from right to wrong? Nine fixed and none broken is a real gain, whatever the total says. Seven fixed and five broken is a different prompt and not a better one, and the five deserve a look before anything ships.

## Regression slices, pipeline tiers, and the two numbers beside quality

Because everything flows through one shared context stream, editing one sentence or swapping one model version can quietly degrade unrelated tasks. Save a baseline, change one variable at a time, re run everything, and inspect individual category slices rather than only the headline average. A headline score climbing from eighty four to eighty seven percent can hide questions about permissions collapsing from ninety to seventy, if those questions are only a small slice of traffic.

Tier your test suite inside continuous integration by speed and cost. On every code push, run deterministic zero cost unit tests over prompt builders, parsers and stored edge responses including truncated outputs, refusals and thinking blocks preceding text. Whenever prompts, tools or model settings change, run a focused thirty to fifty case core evaluation reporting diffs right inside the pull request, setting tolerance bands to absorb tiny natural noise while keeping zero tolerance blockers on hard safety rules such as zero tenant leaks. Overnight or pre release, run the complete multi trial suite inside the asynchronous batch lane at half price.

Always display quality beside two other numbers: cost per finished correct job and latency percentiles. Check both the median, where half of users finish, and the ninety fifth percentile, which exposes the slow tail writing angry support tickets. Pick the cheapest, fastest configuration clearing your quality bar.

## Observability and multi turn trajectories

In production you see only what you recorded ahead of time. So record the same facts for every call, as structured fields and not as free text. A trace identifier that connects every step of one run. A code for the user or tenant that does not reveal who they are. The prompt version, the model and the effort level. The token counts, with cached and thinking tokens separate. The latency and the stop reason. The names of the tools, the identifiers of the retrieved documents and any validation failure. And the signals from users, such as an edit or a thumbs down. Keep raw customer content and secrets out of the default logs.

For agents, capture each turn as a span in a trace, so that you can see the exact crossroads where a run went a different way. Save golden traces from runs that went well. Whenever a provider updates a model, or you change a tool description or a prompt, replay those tasks and compare the paths side by side. The second worked example at the end of this part shows what that catches.

## Six suspects when debugging, and two classic cases

When production misbehaves, resist patching the prompt first. Capture the exact failing request as sent, replay it several times to check whether the failure is deterministic or intermittent, and interrogate six suspects in order.

The first suspect is the context. Put the perfect, hand picked source paragraph into the request and run it again. If the answer is suddenly right, retrieval was the culprit.

The second is the wording of the prompt. Keep the same context, and simplify or clarify the instructions.

The third is the tools. Look at the raw inputs and outputs of each call, and call the tool by hand without any model.

The fourth is the model's capability. Send the identical, clean request to a stronger tier or at higher effort, and do that only after the first three suspects are cleared.

The fifth is the settings. Look at the stop reason and the output cap for a silent truncation.

The sixth is your own code. Check how messages are serialized, how history is cut, and how the blocks of the answer are parsed.

Two real cases show why discipline pays off. A team that ran a documentation assistant for its API swore that the model invented a wrong upload limit one time in five. Replaying one failing request failed ten times out of ten, so the failure was deterministic. Inside the retrieved context sat the page for a retired version of the API, which the search returned whenever the question contained the word "legacy." Taking retired versions out of the index ended the mystery without doubling model spend.

In a second case, a review assistant kept missing problems near the end of large files. Everyone blamed the model's attention over long inputs. One engineer simply looked at the payload, and found that every large file ended after exactly sixteen thousand characters. A helper written a year earlier cut each file to that length without saying so. Models do not lose interest at exactly sixteen thousand characters; programmers write that number.

## Experiments in production and closing the loop

Offline evaluations prove a change looks healthy before launch; real users confirm it moves business reality. Split experiments by user rather than individual request so nobody switches assistants mid sentence. Declare your primary metric and safety guardrails like errors, latency and cost before starting. Ramp from a small percentage, tag every request with its exact variant, wait full weekly cycles so weekday and weekend habits balance out, and keep prompt version rollback as fast as flipping one configuration flag.

Turn every escaped production mistake into a permanent evaluation case so your team pays for each bug only once. Over a year, a well curated evaluation set becomes more valuable than any single prompt you write.

## Worked example: benchmarking a migration checker

Suppose your team changes the prompt or switches models on a bot that checks database migrations before they run, and wants objective proof before enabling it for thirty services.

Your incident history already holds the goldmine. Walk back through two years of incidents. For each one that a migration caused, such as a table locked at noon, a column dropped while old code still read it, or a backfill that filled the disk, find the migration exactly as it was merged. Thirty of those form your positive set, each annotated with the statement that did the damage and with what went wrong.

Now add the half teams forget: thirty migrations from the same period that ran without any trouble, where the right behavior is staying quiet or offering minimal notes. Without clean controls, the benchmark crowns the most nervous bot, the one that warns about every statement.

Track two competing metrics side by side: the share of harmful migrations that were caught, and the number of false alarms for each harmless one. The first tells you whether the bot prevents disasters. The second decides whether engineers trust it or add a flag to skip it within a month. Finally, give the bot the schema as it was before each migration and nothing from afterwards, so that it cannot cheat by reading the later repair or the incident report, and keep a closed subset reserved strictly for comparing models.

## Worked example: catching a silent drift at step seven

An autonomous support agent resolves billing disputes cleanly in six turns on Monday. On Wednesday, after a minor tool description tweak and a routine minor model update, customers begin seeing slower replies and slightly higher refunds, yet single turn evals remain green and zero exceptions fire.

Diffing saved golden trajectories reveals the hidden drift inside two minutes. Before the change, the agent searched orders first, inspected payment status second and checked policy third. After the change, ambiguity inside the updated description nudged it to call a broad search twice, recover from an invalid argument error, skip checking a subtle exclusion rule and waste four extra turns carrying giant tool outputs.

Nothing crashed. No unit test blinked. Golden trace replay caught a step seven drift in five minutes that monthly invoicing would have hidden for five weeks.

## What to remember from part nine

Replace exact string checks on model outputs with statistical evaluations, while keeping classic unit tests for all deterministic wrapper code.

Set multi dimensional success bars up front. Build messy realistic datasets, include clean control cases for alarm systems, and guard a sealed holdout set.

Pick the simplest reliable judge. Cross family model judges need clear rubrics, structured verdicts, reasoning before verdict, human calibration and length bias checks.

Evaluate coding agents on pinned repository snapshots with hidden tests and repeated runs, separating environment flakes from model defects.

Measure how much a score moves when nothing changes, and call a change an improvement only when it clearly beats that. When totals are close, read the cases that flipped.

Slice regression metrics by category, tier evaluations across the build pipeline, and pair quality with cost per finished job plus ninety fifth percentile latency.

Log structured trace metadata and replay golden trajectories after model or tool upgrades. Debug systematically across context, prompt, tools, model, settings and your own code.

Run production experiments split by user with pre declared metrics, whole week cycles and fast rollback, turning every real failure into a permanent test case.