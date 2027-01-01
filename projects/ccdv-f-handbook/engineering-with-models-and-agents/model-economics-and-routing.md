# Part One. Model Economics, Capability, and Routing

Picture an architecture review at the end of a quarter, with two services on the agenda.

The first is a small service that puts a label on every failed run of the build pipeline: a flaky test, a real regression, broken infrastructure or a dependency that moved. It was written during a bad week by somebody who wanted it to be right, so it calls the deepest reasoning model the company has access to. It has worked well ever since. It also costs tens of times more than it needs to, because the smallest fast model in the same family puts the same label on the same log in a fraction of the time. Nobody knows, because nobody ever ran the comparison.

The second service makes the mirror mistake. It is an assistant that plans database schema changes that touch several services at once. It began as a prototype on the cheapest model, the prototype became the product, and the decision was never opened again. Its plans are acceptable, never sharp. Every so often it forgets a consumer that still reads the old column. Engineers have rewritten the system prompt fifteen times, and nobody says out loud that the model chosen for the prototype has become the ceiling of the entire product.

Those look like opposite failures, yet they are the same failure. Nobody measured anything. One service got its model because the moment felt serious, the other because the prototype was cheap, and neither seriousness nor list price tells you whether a model can hold the reasoning required for your task.

That is the foundation of this part. Choosing a model is an engineering decision with measurable inputs, and it is a decision you will repeat every time a new generation ships across Claude, OpenAI, Gemini or the open weight world. Your goal is not to memorize one winner today. Your goal is to build a team habit that picks the right tier in an afternoon.

## Fast, balanced, deep and local tiers

Modern hosted model lineups almost always organize themselves into three practical tiers, sometimes with a fourth tier for the hardest reasoning problems. Using Claude as our concrete anchor, you see Haiku at the fast and inexpensive end, Sonnet in the balanced middle, Opus for deep multi step engineering and knowledge work, and Fable as an escalation target when demanding reasoning still falls short at higher effort. OpenAI, Gemini and other providers mirror the same shape: lightweight models built for high volume extraction and routing, balanced workhorses for everyday chat and coding, and heavyweight reasoning models for subtle bugs, complex planning and long horizon work.

Do not picture these tiers as a moral ladder where every step makes the previous step obsolete. Picture a line with speed and unit cost at one end, and sustained reasoning depth at the other. A lightweight model shines at jobs whose answer already sits on the page: tagging a ticket, pulling structured fields out of an email, normalizing a date, deciding which queue owns a message. A balanced model handles most structured code edits, standard endpoints and tool using customer assistants. A deep model shines when step thirty five of a plan has to remember why step four was chosen.

Alongside hosted providers sits a fourth option that every software team should weigh consciously: open weight models running on your own servers or a dedicated cloud cluster. Open weight models change two variables immediately. First, sensitive data never leaves your boundary, which simplifies strict regulatory rules and eliminates third party retention worries. Second, once you own or reserve the hardware, your marginal cost per token looks flat instead of growing linearly with every call.

The trade off is real and rarely free. Hosting your own model buys privacy and control, and hands you a new operations job: sizing graphics memory, patching serving software, watching latency spikes when traffic doubles, maintaining fallbacks and upgrading weights yourself. For a small team calling a model intermittently, hosted services almost always win on total engineering cost. For a massive, steady, repetitive workload, or a regulated environment where external transfer is forbidden, a fine tuned or quantized open weight model can pay back its infrastructure quickly.

## How to pick without guessing

Forget the number of lines of code in a task. Replacing a deprecated logging call at four hundred call sites looks big and is easy, because the type checker tells you within seconds if one call was missed. A race condition hiding between two microservices may end in a two line fix, yet finding it requires holding a sequence of concurrent states and failure timings in your head at once.

Ask two questions instead. First, how many facts must the model hold together simultaneously to get the right answer? Second, how quickly and cheaply will you notice a mistake?

When the answer sits in the text waiting to be copied, or when a compiler, schema validator or test suite catches an error in two seconds, start small. When several constraints interact silently, or when a mistake hides for three months until a customer loses money, start stronger and invest in reasoning depth.

The pricing jump between tiers reinforces why checking the small tier pays off so dramatically. Across hosted providers, the gap between a heavyweight model and a balanced model is often a factor of two to five. The gap between a balanced model and a fast lightweight model is often a factor of ten or twenty. Moving a high volume classification job from a frontier reasoning model to a fast model does not shave fifteen percent off your bill. It removes an entire zero.

## When to escalate, and when you cannot judge

A disciplined team treats the heaviest reasoning tier as an escalation, not a default. Start on your capable baseline model, measure against real tasks, turn up its reasoning effort setting first if it falls short, and escalate to the heaviest tier only with measurements in your hand. "We measured" is an engineering reason. "This feature is important" is not.

Still, every experienced developer hits an uncomfortable case where that rule stalls. Suppose a strong model has rewritten your permission checks as a new authorization module, four thousand lines across thirty files. The code looks clean, the lint checks pass, the tests are green, and yet you feel uneasy because there is far too much to verify by hand. Should you rerun the whole generation on the most expensive model?

Usually not. Running the whole job again on a stronger model hands you another four thousand lines that look equally tidy, twice the bill, and the exact same uncertainty. When you cannot tell whether a result is good enough, the bottleneck is verifiability, not intelligence.

Fix verifiability first. Before generating code, write down five to ten concrete statements that must be true, including weird inputs, error behavior and performance expectations. Sketch one small example of how a real caller uses the interface; if calling it feels clumsy, the design is wrong regardless of how clean the internals look. Review smaller slices, concentrating your human attention on the parts that are expensive to reverse: public interfaces, data shapes, security boundaries and concurrency. Then ask a fresh model session that has read only the specification, not the implementation, to write adversarial tests and hunt for a failing input. A failing test beats a polite review opinion every time.

Only after you have made the failure concrete does the right action become clear. If the code neatly does the wrong thing, your specification was vague, and a stronger model will not rescue a vague specification. If you find isolated ordinary bugs, fix them where you are. If the specification is crystal clear yet fixes keep breaking other parts or subtle reasoning keeps collapsing, then escalate. And when the stakes are genuinely high and a design mistake costs weeks, spending the heavy model specifically to review the architecture and riskiest module costs far fewer tokens than rewriting everything from scratch.

## The temptation of the giant context window

Modern models across Claude, OpenAI and Gemini advertise huge context windows, often hundreds of thousands or a million tokens or more. You can dump an entire book, an entire log archive or a sizable slice of a repository into a single prompt. That convenience invites a quiet habit: if everything fits, why bother selecting what matters?

Think about asking a senior colleague to look at last night's outage. You could send the forty lines of log around the failure and the one function involved, or you could send a link to the whole log archive and the whole repository and say, "It is somewhere in here." The colleague might find it. You will pay more, wait longer, and raise the odds that the one line that matters is passed over in the middle.

Three separate costs stack up when you stuff the window. First is money: even when a provider charges a flat rate across long contexts, nine hundred thousand input tokens on every turn of a conversation adds up frighteningly fast without caching. Some models also have sharp price cliffs where crossing a size threshold raises the rate on the entire request, cached tokens included. Second is latency: the model must read the entire prompt before emitting the very first word, turning a snappy interface into dead silence. Third is attention: picking one exact clause out of eight hundred thousand tokens of boilerplate is measurably harder than reading the three relevant passages. A crisp retrieval step that trims eight hundred thousand tokens down to twenty thousand is one of the rare engineering wins that improves cost, speed and accuracy simultaneously.

Treat a giant context window as headroom for long running tasks, tool results and careful synthesis when you truly need the whole artifact at once. Do not use it as an excuse to stop searching.

## Prompt caching and why providers differ

If you ask a team why their agent bill came in four times higher than their spreadsheet predicted, the culprit is almost always ignoring how tokens are billed. There is rarely one single token price. There are four: ordinary input, output, writing to cache and reading from cache. Output almost always costs several times more than input, and hidden reasoning tokens are billed as output.

In multi turn applications and agent loops, prompt caching decides whether the economics work at all. Caching stores the computed prefix of your prompt on the provider's side so that subsequent calls sharing the exact same beginning skip reprocessing it. Writing to the cache costs a bit more than ordinary input on explicit caching schemes, while reading back from the cache costs only a small fraction, often one tenth down to one twentieth or one fortieth of fresh input depending on the model.

Because cache hits depend on an identical prefix, order matters ruthlessly. Place tool definitions first, system instructions next, static reference documents after that, and changing user messages or timestamps at the very end. One real team turned caching on, saw almost no cache hits for weeks, and eventually found the cause in their own code. The tool definitions were built from an unordered map, so every server process wrote out the same tools in a different order. The prompts looked identical to a human and never started with the same bytes. Sorting the tools by name dropped the bill overnight.

This is one place where ecosystems differ in a helpful way to remember. Anthropic uses explicit cache markers on chosen boundaries with configurable lifetimes, requiring a minimum prefix length before caching activates. OpenAI relies primarily on automatic prefix caching for long repeated prefixes, while Gemini offers both implicit caching and explicit context caches you manage separately. The exact API spelling changes by vendor, yet the rule for your code is identical everywhere: keep the static front byte for byte stable, push volatile details to the tail, and verify cache hit counts in your usage logs rather than assuming caching is working.

Also remember that caches belong to a single model. If a router sends some requests to a small model and some to a large model with the same long system prompt, each model builds and pays for its own cache independently.

## The half price lane for work nobody watches

Nearly every provider offers an asynchronous batch lane alongside live requests. You bundle thousands of independent requests, submit them as a job, and collect the outputs later, usually within an hour or a day. In exchange for giving up immediacy, you typically pay half price for both input and output tokens, with identical model quality.

The decision rule takes one sentence: is a human sitting in front of a screen waiting for this answer? If yes, send it live. If nobody is waiting, send it to a batch.

Once you carry that rule around, you notice live traffic bills hiding everywhere. Release notes drafted from the week's merged pull requests. Descriptions for two hundred thousand products in an old catalogue. Documentation comments for a legacy module that never had any. The weekly audit of your dependencies. Your evaluation suite in continuous integration. In most companies, those jobs travel through the live endpoint simply because somebody copied the existing client wrapper. Moving unattended work to the batch lane cuts cost in half without lowering quality by a single point.

Watch out for the subtle interaction with routing and evaluations. Never try to save money on an evaluation suite by running tests on a cheaper model than you ship, because then you are testing a product you do not run. Test the real shipping model, and save money by running the evaluation in a batch.

## An on call assistant in numbers

Put those pieces together on a realistic developer tool. Imagine your team builds an assistant that writes the first summary for every production alert, four hundred alerts a day, so that the engineer on call starts with a diagnosis and not with a blank page. Each request sends twenty five thousand tokens of runbooks and service descriptions that stay identical, plus eight thousand tokens of recent log lines, and receives roughly two thousand tokens of reasoning and summary from a heavyweight model.

Sent naively, every single summary pays full input price on all thirty three thousand tokens plus output on the two thousand. Once you pin the twenty five thousand tokens of runbooks at the front and cache them, the repeated part costs about a twentieth of what it did, leaving output tokens as the largest remaining slice of the bill. That immediately tells you where your next optimization belongs: do not waste an afternoon squeezing five hundred words out of your runbooks. Instead, ask whether a warning about disk space needs the same reasoning depth as a failure in the payment path.

Then one night a single summary costs five times as much as normal. A service was restarting in a loop and printed the same stack trace nine hundred times, so the log part of the request grew to sixty thousand tokens that say one thing. Collapsing repeated lines into one line with a count before calling the model is a few lines of code, removes the spike, and improves the summary because the three lines that differ are no longer buried under noise. And if you also produce a weekly report on which alerts keep coming back, nobody is waiting for it, so route it through the batch lane for half price.

## Reasoning effort and hidden thinking tokens

Modern frontier models across Claude, OpenAI and Gemini integrate adaptive reasoning: the model pauses to work through hard steps internally before producing its visible reply. Instead of writing elaborate prompt recipes begging the model to think step by step, you control how deeply it invests with an effort or reasoning dial.

Treat that dial seriously, because it affects more than cleverness. Turning effort up causes the model to deliberate longer, verify more often, make extra tool calls and sometimes write longer replies. Turning effort down tells it to favor speed and directness. Crucially, the dial shifts the entire operating range. Many engineers hear that thinking is adaptive and leave the dial at maximum all day, assuming easy prompts will stay cheap. They stay cheaper than hard proofs, yet the model still believes you asked for maximum thoroughness, so it double checks simple forms and wastes seconds and money. Set effort low for extraction, formatting, commit messages and classification. Turn it up for multi step debugging, subtle concurrency, architecture decisions and hard synthesis.

Always set the effort level explicitly in your code rather than inheriting a silent default. Providers change defaults between model generations, so upgrading a model string without explicitly setting effort can make your application think less or spend far more without a single line of behavior changing in your review diff.

Keep four operational surprises in mind when reasoning tokens are active. First, output token caps usually cover thinking and the final answer together. If you cap output at four thousand tokens and the model thinks for three thousand nine hundred, your visible answer is truncated with no exception thrown, only a stop reason saying the limit was hit. Second, reasoning tokens are billed at the output rate, which is often invisible unless you log the separate reasoning count in the usage object. Third, on some providers, prior turns' thinking stays inside the conversation history and gets re-billed as input on later turns, making long conversations grow faster than expected. Fourth, switching effort mid conversation can break your prefix cache on providers that encode effort into the prompt preamble, so keep one effort level for the life of a cached conversation unless you use a dedicated per message option.

Finally, tune the effort dial before fighting with prompt wording. Sentences like "do not overthink" are brittle and wording sensitive. The explicit dial was engineered for that exact job.

## Latency, streaming and the silence before the first word

A product that completes in four seconds can feel effortless or sluggish depending on when the first word appears.

Two metrics govern latency. Time to first token measures the silence while the model ingests your prompt and completes any initial thinking before emitting its first visible character. Total completion time measures when the entire reply finishes. On an interactive coding assistant or chat interface, time to first token dominates how fast the software feels. On a background queue worker feeding a validator, nobody stares at the screen, so total throughput matters and streaming buys nothing.

Stream whenever a human watches the reply arrive. Remember that heavy hidden reasoning delays the very first visible token even when streaming is turned on. For fast interactive steps, lower the effort dial, stream progress indicators or brief thinking summaries when supported, and measure the ninety fifth percentile latency rather than the average. Averages flatter slow tail calls; percentiles show you the users who close the tab.

## Routing, escalation rates and multi provider fallbacks

Few production systems have only one kind of request. Think of how a sensible team handles its own pull requests. A dependency update with green tests gets a quick look from whoever is free. A change to the payment ledger goes to the engineer who designed it. Sending every typo fix to the principal engineer wastes scarce capacity, and letting the newest hire approve a ledger change alone is reckless. You sort first, and pass the hard cases up.

In AI engineering, routing is often the biggest single cost reduction available. Three patterns cover almost every use case.

The first is try cheap, verify, and escalate. A fast model does the work. Then ordinary code checks the result, with a schema validator, a compiler, a checksum on the invoice or a lookup in the database. Only when that check fails does the request go to a strong model. This is the pattern to prefer, because the decision to escalate is made by code and not by an opinion.

The second is escalation on confidence, where the small model reports how certain it is. Treat that with caution, because a small model can be confidently wrong, and it is wrong most confidently on exactly the cases you wanted it to pass on.

The third is classify first. One tiny call looks at what the request is about, and sends questions about deployment, questions about the data model and requests to change code to different prompts, different tools and different models.

Every router lives or dies by one metric: its escalation rate, the share of traffic that fails on the cheap path and gets paid for twice. Put that metric on your dashboard on day one. When a balanced model costs half as much as a deep model, escalating more than half your traffic makes the router more expensive than calling the deep model directly. Even with a twenty to one price gap, high escalation silently doubles user wait times. Watch for drift as customer documents get messier or validators get stricter.

Beyond routing for cost, build a fallback chain for resilience. Cloud regions blip, traffic bursts hit rate limits, and serving updates can occasionally reject harmless requests differently. Wrap your provider calls behind one small internal interface that handles bounded retries with backoff on transient errors, then falls over to a secondary region, cloud host or entirely different model family such as switching from Claude to OpenAI or Gemini.

The secret to a fallback that actually works at two in the morning is prompt portability. Avoid anchoring your core business prompt to one provider's quirky header or non standard parameter. Keep the prompt clean, keep schemas standard, test the fallback model against your real evaluation suite regularly rather than discovering broken formatting during an outage, and log which model actually served every response so a weekend fallback never runs unnoticed.

## Cost per finished, correct job

Price lists tell you the cost of one million tokens. Your business only cares about the cost of one job, finished and correct. Those two numbers regularly point in opposite directions.

Four forces pull them apart. First are retries: a model that succeeds seventy percent of the time needs roughly one point four attempts per success, raising its true cost by forty percent before counting latency. Second is output verbosity and hidden thinking: a model that deliberates for four thousand tokens to deliver a two hundred token answer bills twenty one times the output of a direct answer. Third is turn count in agent loops, which compounds quadratically because every turn re-reads everything before it, like a build with no cache, where every step compiles every earlier file again. A deep model that solves a debugging task in six turns can genuinely cost less overall than a cheaper model that flounders for thirty turns. Fourth, and largest of all, is human time: if an engineer spends five minutes fixing output from a cheap model, that salary dwarfs every token involved.

So record a few facts for every completed job. The model and the effort level. The tokens, with input, cached, output and thinking counted separately. The number of turns. Whether it escalated, whether it retried, and above all whether it actually succeeded. Then divide the total spend by the number of successful jobs. Teams that start measuring that ratio usually discover both a high volume job that a small model handles cleanly and a tangled agent job where a stronger model saves money by finishing sooner.

## A budget with an owner

It is the last week of the quarter. Your largest customer wants the new summarization feature switched on for all four thousand of their users, and the account manager asks one simple question: what will that cost us each month? Nobody can say. Every service calls the provider with the same key, the provider's dashboard shows one line for the whole company, and the logs record that a call was made, not what it was for.

A senior engineer makes that question easy in the first week of the project, and it takes less than a day. Give every service and every environment its own key or its own project, so that the provider's own report already splits the bill for you. Then add three labels to every request in your own logs. Which feature made the call, which team owns that feature, and which customer it was for. Now you can answer the three questions that always come. What does this feature cost for each customer who uses it? Which customer costs more to serve than they pay? And what changed after last week's release?

Next, set limits that act, and not only limits that report. Give each key a monthly cap with an alert at one third and at two thirds, so that the surprise arrives while there is still most of a month in which to do something about it. Give each customer a daily cap, enforced in your own code, so that one customer's integration retrying in a loop cannot spend what belongs to all the others. And give each single job a cap, so that an agent walking in a circle stops after fifty cents and not after a weekend.

Finally, treat the budget as an input to the design. If the product manager says that a feature may cost half a cent each time it is used, that number chooses the model, the effort level and the size of the context before anybody writes a prompt. A feature that reads a whole repository on the strongest model cannot cost half a cent, and it is far better to discover that at the whiteboard than in the pricing meeting.

## Rate limits are capacity planning

Every hosted provider limits how many requests and how many tokens you may send in one minute. Developers tend to meet that limit as an error on a busy afternoon, and treat it as bad luck. For a team lead it is ordinary capacity planning, the same kind as database connections.

Work it out once. Take your busiest hour, the tokens in one request including the long prefix, and the number of requests in a minute. Compare the result with your limit. On several providers the tokens that are read from the cache count less against the limit, or not at all, which is one more reason to cache. If the launch you are planning needs three times your present limit, you want to know that a month before, when raising it takes an email, and not on the day of the launch.

Then decide what happens at the limit, because sooner or later you will reach it. Requests from a person who is waiting go first, and background work waits in a queue. A retry waits a little longer each time and adds a small random delay, so that a thousand clients do not all come back in the same second. And one noisy job must not starve the others. The most common bad design is one pool for everything, where the evaluation suite, the nightly backfill and the paying customers all draw on the same allowance, and the customers lose. Give unattended work its own key with its own limit, or send it through the batch lane, which usually has a separate allowance.

## Version pinning and boring migrations

Models evolve and retire constantly. A product built on AI has to survive model upgrades without turning Tuesday morning into an outage.

Pin exact model versions in production wherever a provider offers them, never vague rolling aliases that change behavior while you sleep. Know your provider's naming convention carefully: some providers attach dates to fixed snapshots, while newer model families such as modern Claude generations treat the clean dateless version string itself as the immutable snapshot. Also remember that weights stay fixed while the serving stack around them evolves, so a pinned name protects you against sudden version swaps, and your evaluation suite protects you against subtle infrastructure shifts.

Keep every model identifier in one central configuration file rather than scattered across nine scripts, test configs, notebooks and build pipelines. When a retirement notice arrives, often with only sixty days of warning, check your provider usage export to catch forgotten cron jobs and internal tools. Remember that cloud resellers such as Amazon Bedrock or Google Cloud Vertex follow their own deprecation calendars and name prefixes.

Before flipping traffic, test the new model explicitly against your evaluation suite. Check for removed parameters such as sampling temperature on reasoning generations, shifted default effort levels, and stricter conversation rules. Look for silent code bugs too, such as taking the first response block assuming it is text when a reasoning model puts a thinking block first. Filter blocks by type instead of position. Roll out to a small slice of traffic first, watch cost per finished job and error slices, and keep switching back as simple as reverting one setting.

## What to remember from part one

Pick models by reasoning depth and feedback speed, never by prestige or list price alone. Hosted lineups split into fast, balanced and deep tiers; open weight models trade infrastructure work for privacy and flat marginal cost.

Treat the heaviest tier as an escalation backed by measurements. When you cannot tell if a result is good enough, make it verifiable with specs, smaller slices and adversarial tests before switching models.

Giant context windows are headroom, not a substitute for retrieval. Long prompts cost money, delay the first word and dilute attention.

Output and hidden reasoning tokens bill higher than input. Prompt caching transforms multi turn economics: put static definitions first, volatile data last, and verify cache hits in logs even though caching mechanics differ across providers.

Send work nobody waits for to the asynchronous batch lane for roughly half price. Keep evaluation suites on the real shipping model and save money via batching.

Set reasoning effort explicitly, keep one level inside a cached conversation, and remember output limits cover thinking plus answer together.

Stream whenever a human is watching, and track time to first token plus ninety fifth percentile latency.

Build routers measured by escalation rate, and build portable fallback chains tested regularly across regions or providers.

Give every service its own key and every request a label for its feature, team and customer, so that the bill can be explained. Set caps that act for each key, each customer and each job, and plan rate limits like any other capacity.

Judge models by cost per finished, correct job, not price per token. Pin model versions in one config file, keep an inventory of forgotten jobs, and migrate through evaluations and gradual rollouts.