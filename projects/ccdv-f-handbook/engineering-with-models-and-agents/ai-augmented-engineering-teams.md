# Part Twelve. AI-Augmented Engineering Teams

Most advice about artificial intelligence stops at the individual developer: better prompts, faster scripts, sharper tools. Yet software is rarely shipped by one person sitting alone. It is built by a team over years, with changing members, evolving architecture, shared on call rotations and real business consequences.

Give ten engineers powerful coding agents without updating team habits, and output explodes immediately. Pull requests triple in size. Code reviews clog. Three slightly different ways to validate inputs appear inside one repository. Junior engineers merge patches they could not explain under questioning. And three months later, velocity paradoxically slows down because nobody holds a clear mental model of the system anymore.

This final part is about avoiding that trap and turning individual speed into durable team capability.

## What to hand over, and what to keep

The first decision a team lead makes, many times a day, is which work goes to an agent at all. Most teams decide by habit, or by how boring the task looks. There is a better way, and it uses the two questions from part one. How easily can we check the result? And how easily can we undo it?

Take four tickets from one sprint board.

The first is to add a field to an internal admin screen. A test and a glance at the screen check it, and reverting it is one click. It is easy to check and easy to undo. Hand it over completely, and review the result like any small pull request.

The second is to rewrite the nightly job that calculates commissions for the sales team. Reverting the code is easy. But the result is hard to check, because wrong numbers look just like right numbers until a salesperson complains six weeks later. Here the agent may write the code, and a person owns the checking. Replay last month's data through the old version and the new one, and compare every figure before anybody trusts it.

The third is a migration that drops three old columns. It is easy to check and impossible to undo. The agent can write it and test it on a copy. A human runs it, after a backup, with a second person watching.

The fourth is the design of how customer permissions will work across the new product line. It is hard to check, because there is no test for a good design, and hard to undo, because everything else will be built on it. Keep it. Use the model as a sparring partner that attacks the design, as you heard in part two. The decision, and the name under it, belong to a person.

The mistake is to treat these four alike, in either direction. A team that hands over everything gets commission bugs, quickly. A team that hands over nothing, because of the fourth kind, wastes its senior people on admin screens. So put the two questions on the board, as two marks on each ticket during planning. It takes ten seconds a ticket, and it settles most arguments about whether a piece of work is safe to delegate.

## The first ninety days

Suppose you lead a team of eight, and the company has just bought licenses for a coding agent. There are two common ways to introduce it, and both fail. The first is an announcement that everybody should use it from Monday. Three people love it, three try it once on a hard problem and give up, and two never open it. The second is to wait and see. Soon everybody uses a different tool with a personal account, and company code goes to places that nobody approved.

A rollout that works looks more like introducing a new build system than like buying a tool.

In the first two weeks, measure where you stand, and set the borders. Write down today's numbers for lead time, for how long a pull request waits for review, and for how many changes are rolled back. In three months somebody will ask whether it helped, and without a baseline the answer is a feeling. Decide together with security which tools are approved and what may never be pasted into them. And write the first lean instruction file for your main repository.

In weeks three to six, run a pilot with two or three volunteers, on real tickets from the board and not on toy tasks. Ask them to keep a short log. What worked, what failed, and which sentence in the instruction file would have prevented the failure. Once a week they show the whole team one success and one failure, in fifteen minutes. The failures are the valuable half. They tell everyone else which tasks to avoid at first, and they keep expectations honest.

In weeks seven to twelve, bring in the rest of the team, together with what the pilot produced. An instruction file that has already been corrected twenty times. Two or three skills for the team's own rituals. The hooks that guard formatting and migrations. And the working agreements about pull requests that you will hear in a moment. People who join now do not start from an empty prompt. They start from what their colleagues have already learned.

At ninety days, look at the baseline again, and expect a mixed picture. Usually the small tasks became much faster, the review queue became longer, and the big tasks did not change. That is a normal result and a useful one. It shows you the next constraint to work on, and it is nearly always review.

## Reviewing AI authored pull requests without rubber stamping

When writing code gets cheap, human attention becomes the scarce bottleneck. Old code review norms assumed authors typed slowly enough that pull requests naturally stayed modest and thoughtful. Coding agents break that assumption overnight.

Part eleven dealt with who reviews and who approves. Here are the habits around that decision, and you should reset them explicitly. First, cap reviewable change size. An agent can generate fifteen hundred lines in three minutes, yet no tired teammate can review fifteen hundred lines safely at four in the afternoon. Split features into small vertical slices, separating structural refactors from behavioral edits and generated files from hand logic.

Second, ask authors to attach a brief verification note alongside the diff: what changed, what was run with exact output, which assumptions remain, and which parts an agent drafted that deserve extra scrutiny. The person opening the pull request still owns every single line. "The agent wrote it" is never an explanation during a postmortem.

Third, shift reviewer energy away from formatting and naming toward architecture, invariants, edge cases, security boundaries and reuse. Automating style checks, linting, type checks and secret scanning in continuous integration frees human reviewers to ask the questions machines still miss.

## The queue in front of the reviewer

One number predicts trouble in a team with coding agents better than any other. It is how long a pull request waits before a person looks at it properly.

Writing code became several times faster. Reading code did not. So work piles up in front of the reviewers, as in a factory where one machine was speeded up and the next one was not. The signs are easy to recognize. Pull requests wait two days. Authors start three more things while they wait. Reviewers, facing a wall of requests, approve faster and read less. Everyone is busy, and less gets finished.

Faster reviewing is not the answer, because that is rubber stamping under a better name. Manage the queue instead, with three agreements.

First, limit the work in progress. Nobody opens a new pull request while two of their own are waiting for review, and a colleague's waiting pull request comes before your own new task. Finishing beats starting.

Second, let a machine make the first pass and a human the second. An automated reviewer in a fresh context, with the adversarial brief from part two, catches a good share of plain defects before a person spends any attention. The author deals with those findings first. The human then reviews for what the machine is bad at, which is whether this is the right change at all.

Third, match the review to the risk and not to the size, which is what the four lanes from part eleven are for. A change that renames a variable in forty files needs a glance and a green build. A change of twelve lines in the permission check needs the most careful reader on the team and half an hour. If your process gives both of them the same single approval, it is too heavy for the first and far too light for the second.

## Anatomy of a healthy AI assisted pull request

When an engineer opens a pull request drafted substantially with an agent, a four part description keeps review fast and honest.

First, one short sentence stating the user visible problem or requirement, never merely what files changed. Second, the verification block pasting real commands executed and their counts, such as test totals, skipped counts and type check output. Third, explicit assumptions and what was not tested, for example noting that multi currency rounding was deferred or that staging load tests remain pending. Fourth, pointers to the highest risk lines deserving human eyes: permission checks, database queries, concurrency boundaries, external integrations and schema updates. Reviewers skim generated boilerplate safely while focusing sharp judgment right where bugs carry real blast radius.

## Who is responsible when the agent was wrong

One day it happens. A change that an agent wrote, a developer skimmed and a reviewer approved takes down the checkout for forty minutes. In the review meeting somebody says the sentence. "Well, the agent wrote that part."

How a lead answers in that moment sets the culture for years. The answer is calm, and it does not move. The agent has no name in the commit history. The author who opened the pull request owns the change. The reviewer who approved it owns the approval. And the team owns the process that let it through. This is not about blame. It is the only arrangement under which anybody reads anything.

Then run the review as you would for any incident, without blame, and with four extra questions. Was the brief wrong, so that the agent solved a different problem from the one we had? Was a permission too wide, so that it could change something it should never have touched? Was a check missing, so that nothing ran the test that would have caught it? Or was the review impossible, because the change was too large to read? Each answer points to a fix that is better than "be more careful". A line in the instruction file. A deny rule. A hook. A limit on size.

And write one more thing into the working agreement, before the first incident and not after it. An engineer may always say, "I do not understand this change well enough to approve it." That sentence is treated as good work, and never as slowness.

## Preventing architectural drift and hidden complexity

Models excel at local plausibility and struggle with unstated global architecture. Hand three different agents three unrelated tickets inside a growing repository, and each solves its ticket neatly while inventing its own tiny retry wrapper, its own date helper and its own error envelope. Individually every pull request looks clean. Together they dissolve cohesion.

Defend simplicity deliberately. Keep one crisp architecture note inside your shared repository instruction file naming the canonical helpers, error pattern, logging format and forbidden patterns. Require explicit review before adding any new dependency, abstraction layer or shared framework. Watch for speculative generality: agents love adding plugin interfaces, extra configuration knobs and fallback branches nobody asked for. Ask one blunt question during design review: what concrete requirement today stops working if we delete this layer?

Periodically run a focused simplification pass, inspecting duplicated helpers and dead code introduced over the past quarter. In an AI accelerated codebase, deleting needless code matters as much as writing new code.

## Documentation that agents read

For twenty years teams treated documentation as something nice to have, written late and trusted little. A human reader coped, because a human notices when a page smells old, and asks a colleague.

An agent does not ask. It reads the page that describes the deployment as it worked two years ago, and follows it faithfully. So in a team that works with agents, stale documentation has changed from an annoyance into a source of defects. And good documentation has become infrastructure, something that makes every session better.

Three kinds of page repay the effort. The first is the decision record you heard about in part two, which stops an agent from undoing a choice that it does not understand. The second is a short map of the system, one page that says which service owns what, and which module is the modern one. The third is the runbook for operations, written as steps exact enough that an agent with read access can follow them during an incident and tell you what it found.

Keep these pages where the agent finds them, which is in the repository beside the code, and not in a wiki that it cannot reach. Put the date of the last check at the top. And make deleting a page a normal act. A wrong page is worse than a missing one for people, and much worse for a reader that believes everything.

## Onboarding and keeping human skill sharp

A quiet question worries many engineering leads: if agents handle boilerplate, straightforward bug fixes and first drafts of tests, how do newer engineers build the intuition senior engineers rely on during outages?

It is a real risk. Developers who accept every generated patch without tracing how data moves through the system become fast operators of a machine they cannot repair when it stalls.

Turn the same agents into sharper mentors instead. Encourage newer engineers to ask for explanations, execution traces and trade off comparisons before asking for code. During pairing or design review, ask the engineer to walk through the failure path in their own words without reading the assistant's summary. Give junior developers ownership of small end to end slices including writing specifications, verifying edge cases, designing characterization tests and watching real telemetry after deploy. Writing a clear specification for an agent teaches software design faster than typing boilerplate ever did.

## Hiring when everybody has an assistant

The old interview, in which a candidate writes a sorting function on a whiteboard, measured something that is now nearly free. A lead has to decide what to measure instead.

Let the candidate use the tools they would use at work, and choose a task where the tools alone are not enough. A small repository with a real bug whose obvious fix is a bandage. Or a feature request with three holes in it. Then watch how they work, more than what they produce. Do they ask what the feature is for before they type? Do they read what the assistant produced, or do they run it and hope? When it gives them a confident wrong answer, and you choose the task so that it will, do they notice? And can they explain afterwards, in their own words, why the fix is right?

You are looking for three abilities that have become more valuable, not less. Saying precisely what is wanted. Doubting a result that looks clean. And knowing a system well enough to tell where a change is dangerous. For a senior role add a fourth, which is teaching. Ask how they would write the instruction file for this repository, and what they would refuse to let an agent do in it.

## Measuring real engineering outcomes, not volume

Whenever productivity tools arrive, dashboards fill with vanity metrics: lines of code generated, percentage of code written by AI, number of pull requests merged per week. Every experienced engineer knows how easily those numbers go up while customer value stays flat or crashes.

Generating twice as much code that triggers three times as many review loops and two extra incidents is negative productivity dressed up as momentum.

Measure the health of the whole delivery system instead: lead time from idea to verified release, change failure rate in production, time to restore service during incidents, review queue wait time, rework rate and team satisfaction with codebase clarity. Pair those delivery metrics with AI operational health: cost per finished job, evaluation pass rates, escalation rates and how often generated pull requests get reverted or heavily rewritten. If shipping speed rises while defects and recovery time stay steady or drop, the leverage is real.

## Estimates, plans and promises

Six weeks after the rollout, a manager asks the obvious question. "If the tools make the developers twice as fast, can we halve the estimates?"

A lead needs a precise answer, because both yes and no are wrong. Typing the code was perhaps a fifth of the work on a feature. The rest was understanding what is wanted, deciding how it fits what exists, checking it, getting it reviewed, releasing it and watching it. The agents made that one fifth much faster, and the other four fifths a little faster. So a feature is not finished in half the time. It is finished in perhaps three quarters of the time, and only if review keeps up.

What changed more than the speed is what is cheap. A prototype used to cost a week, so teams argued in meetings about which of two designs was better. Now a rough version of each costs an afternoon. So plan differently. Spend the first day of an uncertain feature building two rough versions in order to learn, throw both away, and estimate after that. The estimate gets better, because the surprises have already happened.

And be careful with what you promise upward. Report what was delivered and how stable it is, and never the share of the code that a machine wrote. A team that announces a doubling will be asked for a doubling every quarter. A team that reports a shorter lead time with the same failure rate is reporting something true, and something it can keep.

## Licenses, data and the audit trail

Three dull questions reach every team lead in the end, usually from a lawyer or from a customer's security questionnaire. It is much cheaper to have the answers ready.

What may go into the tool? Write the classes down. Source code may go into the approved tools. Customer data, production credentials and anything under a confidentiality agreement may not, or only to a named provider under a named contract. People follow a short list. Nobody follows "use good judgment" at six in the evening.

What comes out of the tool, and may we ship it? A model can reproduce code that resembles something under a license you cannot accept, and it can add a dependency whose license nobody has read. So the same checks apply to an agent's change as to a person's. Scan the licenses of dependencies in the build pipeline. And give a second look to any large block of code that arrived complete, wherever it came from.

And can we show later what happened? For most teams the commit history, the pull request with its verification note and the agent's logs from the pipeline are enough. In a regulated field, ask early what an auditor will want to see. Keeping a record from the start is cheap, and adding one afterwards is hard.

## Building a shared team asset library

Individually, every developer solves the same annoyances over and over in private chat windows. High performing teams capture those wins once in version control so everybody compounds together.

Maintain four small shared assets right inside your repositories. First, a lean shared instruction file carrying only verified, non obvious project facts. Second, a small catalog of reusable skills for recurring team rituals such as migrations, incident drafts, release notes and review checklists, with human only triggers on risky actions. Third, fast deterministic hooks enforcing formatting, migration immutability, secret blocking and quick verification checks. Fourth, a shared evaluation suite seeded with real historical bugs, tricky customer cases and clean control examples so any team member can test a new model or prompt change in minutes.

Assign lightweight ownership to prune stale rules and evaluations once a quarter, just like clearing dead feature flags. A small, trusted library beats a bloated museum nobody reads.

## Adopting new models calmly as a team

New flagship models, coding agent updates and pricing shifts arrive every few months, surrounded by breathless announcements and benchmark charts. Reacting to each one wastes weeks moving half finished workflows onto every launch.

Schedule one calm half day each quarter instead, and keep the model identifiers in one central place so that the half day is enough.

Pull the latest candidates from your primary provider, from your fallback provider and from any open weight option that matters to you. Run your saved evaluation suite and your repository benchmark, unchanged, against the model you use now and against each challenger. Send it through the batch lane, so that the cost stays small. Then put the result on one page. Accuracy on each critical slice. How stable the agent's path is on the saved tasks. Cost for each finished, correct job. Median latency and the ninety fifth percentile. And whether retention and compliance fit.

Promote a winner only when the gain is clearly larger than the noise of your evaluation and worth the effort of moving. Switch it on behind a flag for a small internal share first, watch the real numbers for a full week, change the one central setting, and write down that the old version is retired. If a challenger barely moves the needle, stay where you are without regret and look again next quarter.

Boring upgrades leave your team free to spend its creativity on customer problems, and not on chasing announcements.

## Two teams six months after adopting coding agents

Picture two product teams of eight engineers adopting modern coding agents on the exact same Monday.

Team A measures success by weekly pull request count and share of code authored by AI. Nobody trims repository instructions, nobody caps pull request size, and everyone runs their favorite tool with personal rules. By week three, throughput looks astonishing. By month four, pull requests routinely cross twelve hundred lines. Reviewers skim neat formatting and click approve to keep queues moving. Four competing retry helpers live in different services. On call engineers spend nights unraveling subtle bugs inside modules nobody truly understands anymore. Lead time actually lengthens, while defect rate quietly climbs.

Team B starts more slowly. Week one sets lean shared repository instructions, a twenty line verification note template for pull requests, three fast hooks protecting migrations, formatting and type checks, and a strict norm splitting changes under a few hundred lines. Week four builds a twenty five case evaluation set drawn from real bugs and clean past pull requests. Six months later, Team B merges slightly fewer raw lines of code than Team A, while shipping meaningful customer features markedly faster, rolling back fewer releases and onboarding new engineers with far stronger mental models. Speed multiplied by discipline compounds; speed multiplied by noise decays.

## What to remember from part twelve

Decide what to delegate by two questions, how easily the result can be checked and how easily it can be undone. Introduce agents with a baseline, a small pilot on real tickets and shared files, and expect review to become the next constraint.

Manage the review queue with a limit on work in progress, a machine for the first pass, and review effort matched to risk. The author owns the change and the reviewer owns the approval, whoever typed it.

Cap pull request size, attach verification notes with assumptions, keep human ownership over every line, and focus human review on intent, reuse, invariants and failure paths.

Counter architectural drift by documenting canonical helpers centrally, blocking speculative abstractions and regularly deleting duplicated code.

Keep decision records, a system map and runbooks in the repository, dated and pruned, because agents believe what they read.

Keep human intuition sharp by asking newer engineers to trace failure paths, write clear specifications and own small slices end to end from design through telemetry.

Measure delivery outcomes such as lead time, defect rate, recovery time and review load rather than lines of code or pull request count.

Estimate from the whole job and not from typing speed, use cheap prototypes to learn before estimating, and report outcomes upward. Hire for precise specification, doubt and system knowledge. Write down what may go into the tools and keep a record of what came out.

Turn individual wins into shared, versioned repository assets: lean instructions, reusable skills, deterministic hooks and real evaluation sets, pruned quarterly.

Evaluate every new model calmly against your own baseline and roll out behind flags instead of chasing announcements.

## Before you take off your headphones

You have reached the end of this handbook. Models, providers, prices, context limits and tool names will look different twelve months from now. Nearly every question worth asking will stay identical.

Did you measure it? Do you need a workflow or an agent? What actually reached the context window? What exact form did the tool receive? What enforces this rule when the model is compromised? How would you notice if a quiet upgrade made step seven worse? And did this speed make the whole team clearer and safer, or only louder?

Carry those seven questions into your next design review, pull request and prompt. Enjoy the rest of your walk.
