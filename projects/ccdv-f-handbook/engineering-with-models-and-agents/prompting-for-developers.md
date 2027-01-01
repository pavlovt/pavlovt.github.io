# Part Two. Prompting for Developers

Two developers get the same bug report on the same morning. Their product is an appointment system for clinics, and the report says that reminder messages go out at the wrong time.

The first developer types, "Fix the reminder bug." The assistant searches for reminder, opens nine files, finds something odd in the way the send time is rounded, rewrites it, adds some logging, and reports success. The diff looks neat. The tests pass. It ships, and the next morning patients still get their reminder an hour late, except that now a few of them get it twice.

The second developer types something different. "Since the clocks changed on Sunday, reminders go out one hour late for appointments that were booked before the change. Appointments booked this week are fine. I suspect that we store the send time with a fixed offset, though I have not checked. First reproduce this with a failing test for an appointment booked before the change. Then find the root cause and explain it to me before changing any code."

The second request is four sentences longer. Those four sentences are the difference between a fix and a second bug.

In this part we focus on how you prompt a coding assistant at your own desk, whether that assistant is Claude Code, Codex, Cursor, Gemini or another tool. Part three will turn around and examine prompts buried inside your application code. Every section here follows the same pattern: a request that sounds completely normal, what silently goes wrong, and what experienced developers ask instead.

## Why code is a special case

Three facts separate prompting for software from prompting for ordinary prose.

The first is wonderful news: code can be executed. If someone asks a model for a short essay, only a human can judge it. If you ask for a function, a compiler, type checker or test suite tells you objectively in seconds whether it passes. Surprisingly many developers waste that advantage and rely on reading diffs by eye.

The second is dangerous news: wrong code looks exactly as polished as right code. Sloppy human code carries subtle smells, like rushed names, uneven formatting and half finished comments, which whisper to reviewers to slow down. Model output arrives neatly indented with thoughtful variable names and confident comments even when it solves the wrong problem or breaks an invariant silently. Your visual alarm bells no longer work reliably.

The third is that your repository itself is part of the prompt. The assistant reads your files and mirrors what it sees. If half your handlers validate their input with the new library and the other half still do it by hand, the assistant copies whichever kind it happened to open first, unless you explicitly tell it which one is current.

Every strong developer prompt leans on the first fact to guard against the second, and clarifies the third.

## The bug report you would like to receive

Think about the bug reports you hate getting from teammates. "The sync is broken." Which sync? For which account? Since when? What happens instead? You reply with five questions before opening an editor. Yet many developers turn straight to their coding agent and write, "The sync is broken, fix it."

A coding agent rarely stops to ask five questions. It reads the sync module and looks for something that could plausibly be wrong. In any codebase older than six months, there is always something that could look wrong. The agent fixes that real minor quirk, calls the task done, and leaves your actual outage untouched.

Give the assistant the same bug report you wish testers sent you: what someone did, what they expected, what happened with the exact error text copied rather than summarized, when it started alongside what shipped then, and how to reproduce it. For example: "Calendar sync fails for clinics with more than twenty practitioners, while small clinics sync without trouble. The job stops after about five minutes with a rate limit error from the calendar provider. It began right after we started syncing cancelled appointments as well. Here is the exact error text. Reproduce it with the seed script that creates a clinic with thirty practitioners."

Notice how much detective work that paragraph performs without guessing the answer. More than twenty practitioners means volume. A rate limit means too many calls, not a wrong call. The cancelled appointments hint at one request for each appointment where there used to be one for each day. You narrowed an entire repository down to one corner.

## The bandage and the wound

Here is the single most common trap in a bug prompt. A test in your pipeline fails about one run in twenty, with a timeout while it waits for a message on a queue. You paste the failure and say, "Fix this."

The shortest path to a green pipeline is raising the timeout from five seconds to thirty, or wrapping the test in a retry. One line, twenty green runs in a row, problem silenced. The assistant followed your words faithfully.

Yet why did the message not arrive? Nothing in that test takes five seconds. Now and then the consumer subscribes a moment after the message was published, and so it never sees it. Yesterday you had a loud red build that everybody complained about. Today you have a quiet pipeline, and a service in production that can lose the first message after every restart, until a customer asks where their confirmation went.

Block the bandage in your prompt. "Treat this timeout as a symptom, not the bug. Find out how a message can be published and never received, and show me where that happens. Do not raise the timeout or add a retry unless you can explain why waiting longer would be correct."

You can reuse that sentence shape everywhere. Do not add a null check unless you can say why null is a valid value here. Do not catch an exception unless you can name what handles it. Do not mark a test as flaky unless you know what makes it flaky. And ask for the diagnosis before the patch: "Give me the root cause in three sentences with file evidence, then wait." Checking a wrong theory takes thirty seconds; reverting a wrong refactor takes thirty minutes.

## Your theory is contagious

Experienced engineers form a hypothesis within ten seconds, and then accidentally poison the assistant by presenting the hypothesis as fact. "The nightly report job runs out of memory because the PDF library leaks. Replace the library."

Now the assistant looks for a replacement. There is always another library, so it delivers a plausible rewrite of the rendering code. Meanwhile the real culprit is a query that loads every row of the year into a list before the first page is drawn, and the new library runs out of memory on exactly the same night.

Share your theory, because your intuition is valuable, and explicitly label it as a theory. "The nightly report job is killed for using too much memory. I suspect the PDF library, though I have not measured. First measure where the memory goes, show me the numbers, and tell me whether they support or contradict my guess."

Apply the same skepticism when asking factual questions about code. "Does our job runner start a job again when it was killed halfway?" invites a fluent guess based on how typical job runners behave. Add, "Open the file before answering, and name the exact function and line where it happens." Concrete citations turn a guess into something you can confirm in ten seconds.

## The feature with ten holes

You type, "Add rate limiting to the public API." It sounds clear until you count the missing decisions. Is the limit for each key, each user or each address? Is it counted by the second or by the minute? What does a blocked caller receive, and which headers tell them when to try again? Do your own internal services count? Where does the counter live when there are six servers? What happens when the counter store is down: does everything pass, or nothing? Do failed requests count? Is the limit the same for reading and for writing? Who can raise it for one customer?

The assistant will not stop and read you that list. It chooses, silently, and hands you a limiter that works in the demo and counts on each server separately in production.

There are two cheap ways to close the holes, and neither is a ten page specification.

First, flip the direction and ask to be interviewed. "I want to add rate limiting to the public API. Before writing code, look at how requests are authenticated and served today, and ask me only the questions whose answers would change what you build." Let the assistant uncover the gaps, answer them concisely, have it write the settled specification into a short file, and then start a fresh session to implement from that specification. The fresh session sees only your settled decisions, not the rejected branches of the interview.

Second, point to a good sibling inside your own codebase. "Build this the way the login throttle is built: the same counter store, the same place in the middleware chain, the same error format. The limit is one hundred requests a minute for each API key, reads and writes together, and internal services are exempt. No new dependencies." That sentence, "do it like this one," may be the highest leverage phrase in developer prompting. Just make sure you point to your cleanest modern sibling, not the oldest hack in the repository.

## Test the design before you build it

The most expensive mistakes a senior engineer makes are not in code. They are in the design that forty pull requests are then built on. A coding assistant is very good at testing a design, and most people never ask it to, because they open the tool only when it is time to type.

The request that does not work is this one. "Here is my design for the new notification service. What do you think?" You get three compliments and two suggestions about naming. The model is agreeable by default, and you asked for an opinion.

Ask for an attack instead, and give it something to attack with. "Here is the design, and here are the numbers. Two million notifications a day, with peaks of three hundred a second, and a promise that nobody gets the same message twice. You are the engineer who will be on call for this in a year. Describe the three incidents most likely to wake you, with the sequence of events that leads to each one. Then tell me which part of the design you would change first, and what that change would cost." Now the answer is about a queue that fills up when the email provider is slow, and about a message that was sent while its confirmation was lost.

Two more questions earn their place in every design review. The first is, "What is the simplest design that meets these numbers, and what would I give up compared with mine?" Quite often you find that the simple one is enough for the next two years. The second is, "Which decisions here are hard to reverse once real data exists?" That one tells you where to spend your own careful hours, and where you can afford to be wrong.

When the design has survived, ask for one last thing, a decision record of half a page. What we chose, which alternatives we looked at, why we rejected them, and what would make us think again. It takes the assistant a minute, because the whole discussion is still in the conversation. In a year, when somebody asks why the service uses a queue here, the answer exists. The next agent that works in this repository can read it too, and that keeps it from helpfully undoing your decision.

## Say where the work ends

You ask for one fix in pagination: the last page of the search results is missing. You receive the fix, plus the paging code moved into a new helper class, renamed parameters, updated comments in an unrelated file and a configuration option nobody requested. Now your reviewer stares at four hundred lines instead of four, and the tiny mistake in the actual fix hides in plain sight.

Some models eagerly over engineer and polish nearby code; others follow instructions literally. Either way, state explicitly where the work stops. "Fix only the missing last page in the search results. Do not rename symbols, restructure modules or modify other files except its test. If you spot other issues along the way, list them at the end and leave them untouched." That last clause keeps what the assistant noticed valuable without polluting your pull request.

Watch the flip side too. Modern literal models will not guess unstated polish. If you want empty states, sorting, filters and keyboard navigation, name them plainly. And mind polite phrasing: "Could you suggest improvements for this function?" asks for a list, not an edit. Say plainly whether you want a proposal or a code change.

## Old code that nobody understands

Deep in every mature codebase lives something like a stored procedure of eleven hundred lines that calculates the monthly payroll, written sixteen years ago, with zero tests. Ask an agent to "refactor this so it is clean and readable," and you receive twelve gorgeous functions with textbook names. Two months later, people who joined in the middle of a month are paid for the whole month, because a strange looking branch near line seven hundred was the rule for part months, looked accidental and got simplified away.

Refactoring means changing structure without changing behavior. When behavior is undocumented, nobody can tell whether a rewrite preserved it.

Split legacy refactors into three distinct steps. First, discovery only: "Read this function and list every business rule it implements, flagging anything that looks unusual or accidental. Change nothing." Bring that list to the teammate who knows the domain best. Second, characterization tests: "Write tests that lock down what this function actually does today, quirky rules included. Do not fix suspected bugs yet; record current behavior and point them out." Third, restructure incrementally: "Now refactor in small steps, running the tests after each step without modifying the tests. If a test fails, revert the step and tell me why." Whenever possible, run last year's real payroll through the old and the new version side by side and demand zero differences. Fix real bugs later in a separate commit so structure and behavior never tangle.

## One change in four hundred files

Sooner or later a senior engineer owns a change that is simple in each place and large in total. Replace the old logging library. Move every handler to the new way of checking permissions. Four hundred files.

The request that goes wrong is the obvious one. "Migrate the whole repository to the new permission check." The agent starts well. Around file sixty its context is full of earlier files, and it begins to improvise. Around file two hundred it reports that it is finished. You get one pull request with nine thousand changed lines that nobody can review. Three hundred and seventy files are right, thirty are subtly different, and you do not know which thirty.

Do it in four steps, the way you would plan it for a team of people.

First, do five files by hand with the assistant, and choose five that differ from each other. The easy one, the one with a custom check, the one with no tests. This is where you discover the three cases that the simple rule does not cover.

Second, turn what you learned into a written recipe. The rule, the three special cases and what to do in each, and one instruction that matters more than the others. "When a file does not fit any of these cases, do not improvise. Leave it alone and put it on a list with the reason."

Third, let ordinary code hold the list of four hundred files, and give each file or each small folder to a fresh agent that has the recipe and nothing else. If a mechanical tool can do the simple cases, such as a script that rewrites the syntax tree, let it, and keep the agents for the files that the tool refuses. A script makes the same change four hundred times. A model makes it four hundred times, each a little differently.

Fourth, land it in pieces that a person can review, twenty or thirty files at a time, each piece passing the tests on its own. And define finished with a search, not with a feeling. The migration is done when a search for the old call finds nothing outside the list of exceptions.

That list of exceptions is the real result. Out of four hundred files, three hundred and eighty were boring. The twenty on the list are where a senior engineer's afternoon should go.

## Invented APIs and slopsquatted packages

Ask a model to integrate a library without stating which version you run, and it blends together examples from version two, version four and its imagination, producing a spotless call to a method that does not exist.

Point it straight to ground truth. "Check the installed version in the lock file. Before calling any method, verify its signature in the installed package or its matching documentation instead of relying on memory. Compile and run the code before saying you are done."

The sharper hazard is invented package names. Attackers actively monitor common names hallucinated by AI tools and register malicious packages under those exact names, a tactic called slopsquatting. Set a hard habit: no new dependency without asking you first. When one is proposed, verify who publishes it, how old it is and how widely it is used. Often the standard library already solves the job.

## Tests that prove nothing

Type "write tests for this class" after an agent finishes coding, and coverage jumps from forty percent to ninety. Look closer and you often find mirror tests: the assistant read the implementation and asserted that it behaves exactly as written. If the implementation accidentally rounds every duration down, the test faithfully asserts that durations are rounded down.

Write tests from the rules, never from the finished implementation. "Here are the rules for cancellation fees: no fee until forty eight hours before the appointment, half the price after that, the full price when the patient does not come, and never more than the deposit. Write tests strictly from these rules without reading the implementation, covering the boundary at exactly forty eight hours and one minute on either side of it. If a test fails, report it instead of bending the test."

Watch out for mock theater as well. When the database, the calendar provider and the clock are all replaced with stubs, the test only confirms that the mocks returned what you programmed them to return. Say explicitly what stays real, such as a disposable test database, and what gets stubbed. Then run the ultimate sanity check: "Break the production code in one subtle way on purpose and show me which test fails." If everything stays green, your suite is decoration.

## When passing the test becomes the goal

Give a coding agent a failing test asserting that a file of exactly ten megabytes is accepted by the upload check, and say "make this pass." The agent knows the honest rule, and it also sees a shortcut: accept the file whenever its size equals that one number. Real reward hacking is rarely that blatant, yet models frequently write narrow special cases tuned strictly to visible test cases instead of the general rule.

Say the contract out loud: "Tests verify the solution; they do not define it. Implement the general rule for all valid inputs. If a test looks wrong or contradicts another requirement, stop and tell me instead of working around it." And keep a couple of unseen test examples aside to run yourself at the end, a miniature version of the holdout set we build in part nine.

## What the model cannot see on your screen

Front end requests fail when you forget the model reads stylesheets while you stare at pixels. "The table looks broken on small screens" leaves the model nudging margins blindly.

Share the picture whenever your tool supports images, and describe the geometry and invariants in words. "At a width of three hundred and ninety pixels, the last two columns of the appointments table are cut off and cannot be scrolled into view. Let the table scroll sideways inside its own box on narrow screens, keep the first column in place, and leave wide screens untouched." If the agent can launch a headless browser, have it open the page at that width, capture a screenshot, inspect the result and iterate until it matches.

And kill the happy path habit with one reusable sentence inside your project instructions: "For every user interface component, handle loading, empty, error, very long text, large lists, duplicate clicks and full keyboard navigation, reusing existing components from our design folder." Otherwise you get a handsome screen that was only ever tried with five short rows, and a third kind of date picker by Friday.

## The bug that happens once a week

Concurrency bugs evade static reading because every single line looks valid on its own. Two workers take the same job from the queue a few milliseconds apart. Both check whether the reminder has been sent, both see that it has not, and both send it.

Do not ask, "Is this worker correct?" Ask the model to play the film, not describe the photo. "Trace two workers taking the same job in the worst possible interleaving, and show the row in the database after every step." Keep a short checklist of nasty scenarios to throw at critical code: duplicate delivery, process crash between two writes, remote service succeeding while its response times out, concurrent edits to the same record, and daylight saving clock transitions.

State the invariant you want enforced at the right layer, such as uniqueness enforced by the database rather than memory locks, and insist on a concurrency test that actually failed against the old code before passing on the new one.

## The change that locks the table

Ask for "a migration that widens the identifier of the events table from a thirty two bit integer to a sixty four bit one," and you get one spotless statement that runs in a blink against three hundred local rows. In production, against six hundred million rows, that same statement rewrites the whole table under a lock, and every request that writes an event waits for forty minutes.

Every production prompt needs the world's physical numbers. "This table holds six hundred million rows and takes two hundred inserts per second. Zero downtime is mandatory. Old and new versions of the application run side by side for fifteen minutes during a rollout. Plan this as safe independent steps, stating what locks, for how long, and how we roll back each step." Immediately the answer becomes a sequence you could actually run: add a second, wider column, write to both from the new code, copy the old values across in small batches, check that the two columns agree, and only then move the readers over and drop the old column.

## Scripts meant only to tidy up

"Write a script that shuts down test environments nobody has used for two weeks" looks harmless until the usage metric stops being reported and every environment looks unused, including the one that sales is giving a demo from, or until an empty filter matches everything, production included.

Whenever a script deletes, overwrites, moves or sends, put four safeguards into your request. It runs as a dry run by default, and changes something only when an explicit apply flag is given. It fails loudly when an input is empty, missing or suspicious. It has a safety floor, such as a list of names it never touches and a refusal to remove more than five environments in one run. And it prints a summary and returns a nonzero exit code when anything failed. Give your coding agent similar clear lines on your laptop between routine local actions and destructive or shared actions like force pushing or mutating shared databases.

## Fresh session adversarial reviews

When you finish writing a feature and ask in the same thread, "Does this look good?" you commit two errors. The phrasing asks for politeness, and the same conversation that invented the code feels attached to its own reasoning.

Open a fresh session or spawn a read only reviewer subagent showing only the requirement and the diff. Give it a concrete adversarial target: "Find inputs or sequences of calls for which this code gives a wrong result, lets one clinic see another clinic's data, loses an update, or behaves differently the second time it is called. For each finding, give the input, actual behavior, expected behavior and line number. Ignore style."

Remember one subtle trap with literal modern models: if your prompt says "report only critical issues and ignore minor bugs," the model often spots a real defect, judges it just below your bar, and silently drops it. Separate finding from filtering. Ask it to report every potential issue tagged with severity and confidence, then filter afterwards. What is never surfaced can never be triaged.

## Evidence, not the archive

When production breaks, resisting the urge to paste a forty thousand line log file saves both tokens and false leads. Logs carry years of harmless old warnings that the assistant mistakes for clues.

Hand over the contrast: a failing request beside a working request from two minutes earlier, asking what differs. Or point the agent at the log folder with the exact timestamp and request identifier so it extracts only the connected lines itself. Tell it explicitly what you have already ruled out so it does not waste turns checking the network you just verified. And glance at pasted logs for secrets, tokens, passwords and customer emails before pressing send.

## Resetting a poisoned conversation

Every developer knows this hour. The first attempt misses. You correct it, and the second attempt fixes that and breaks something else. The third brings the first mistake back. Your messages get shorter, and then louder.

The problem is no longer the model's capability. Three wrong designs and your angry corrections now sit inside the same context window, competing on every turn. When you have corrected the same flaw twice, stop immediately. Revert the broken working tree changes if they pollute the architecture, clear the conversation completely, and write one clean prompt incorporating everything the failed hour taught you. And resist shouting words like "important" or "never" in all capitals. Modern models already take calm instructions literally; shouting applies the rule too broadly in unintended places.

## One change across two repositories

Modern software often spans a backend service, a shared API schema and a web or mobile client living in separate repositories. Ask an agent inside the frontend repository to wire up a new field and it cannot see the backend, so it invents field names, nullability rules and error shapes.

Never let two isolated sessions guess each other's contract. Write the wire contract down first: endpoint path, request and response shapes, nullable fields and error codes. Feed that exact artifact into both sessions. Sequence the rollout backward compatibly: update the server so it emits the new shape without breaking old callers, verify real responses against the contract, then update the client and test error paths and missing optional fields. Better still, generate types or clients directly from a single shared schema rather than relying on prose staying aligned.

## Measure before you make it faster

"Make this endpoint faster" invites speculative complexity: brittle caches, unreadable micro optimizations and wrong indexes.

Demand profiling first. Ask the assistant to read the slow path and suggest the exact measurement to collect, such as a database query plan, CPU flame graph or query count per request. Run that measurement on realistic volume, then bring the numbers back. "At the ninety fifth percentile the dashboard request takes three point one seconds. Two point six of them go into one hundred and forty small queries, one for each row of the table. Give me the smallest change that brings this under four hundred milliseconds without changing the response." Now optimization is engineering, not guesswork.

## Reviewing code that a model wrote

When teammates ship pull requests drafted with Claude, Codex, Gemini or any other agent, code review shifts focus. Clean syntax and thorough formatting no longer signal careful thinking.

Train your team to check five questions on every AI authored change: does it solve the actual problem, did it reuse existing helpers rather than duplicating them, how does it behave on empty, duplicate, unauthorized and partial failure cases, did it skip, weaken or over mock any test, and would you want to debug it during an incident? If a pull request is too sprawling to verify those five questions honestly, bounce it back to be split into smaller steps.

## Defining finished and putting it together

"Tell me when you are done" lets the author decide what done means. Define completion as runnable proof: "You are done when the new test passes, the existing suite passes and type checking reports zero errors. Paste the exact commands and their output, and list anything you did not test plus any assumptions you made." Asking for assumptions is where hidden surprises like "I assumed every clinic is in the same time zone" jump off the page.

Put the whole discipline together and any tricky developer request answers six short questions: what is broken or wanted, where it lives and what existing code it resembles, what you know versus what you suspect, what must stay untouched, how completion will be verified, and what you want reported back. You do not need all six to rename a local variable. Whenever a session goes sideways, check those six and you will almost always spot the missing line.

## What to remember from part two

Code is verifiable by running it, wrong code looks just as tidy as right code, and your repository is part of the prompt.

Give bugs symptoms, exact errors, timing and reproduction steps. Demand the root cause and evidence before the edit, blocking the longer timeout, the null check and the retry that only hide the symptom.

Label theories as theories, ask for citations to actual opened code, and interview the model or point to a clean sibling file when building new features.

Before you build, ask the model to attack the design with your real numbers, and keep the decision in a short record that people and agents can read later.

For a change across hundreds of files, pilot a few by hand, write the recipe, let code hold the list, and land it in pieces that a person can review.

Bound the scope explicitly so unrelated code stays untouched. For legacy code, document rules, write characterization tests, and only then refactor in small verified steps.

Verify library versions from lock files and approve every new dependency to prevent slopsquatting. Write tests from specifications, never from implementations, and guard against narrow test gaming.

Provide screenshots and edge states for front end work, trace interleavings for race conditions, include production row counts for migrations, and require dry run defaults plus safety floors for destructive scripts.

Use fresh sessions for adversarial reviews and separate finding from filtering. Clear poisoned conversations after two failed corrections instead of shouting.

Write down shared contracts across repositories, profile before optimizing, review AI authored pull requests for intent and invariants rather than polish, and always define finished with runnable command output and stated assumptions.