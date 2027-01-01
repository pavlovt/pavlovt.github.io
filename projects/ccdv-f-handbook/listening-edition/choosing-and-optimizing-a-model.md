# Part One. Choosing and Optimizing a Model

Let me start with two teams.

The first team builds a tool that reads incoming support tickets and puts each one into a category. Billing, delivery, technical problem, and so on. The project is important. The director asks about it every week. So when the engineers choose a model, they choose the biggest one, because the work is important and nobody wants to explain later why they saved money on it. Months pass. The tool works well. And every month the company pays about eighty times more than it needed to, because the smallest model in the family would have sorted those tickets just as well. Nobody knows this, because nobody ever tried.

The second team does the opposite. They choose the cheapest model on the first day, build everything around it, and move on. Their product answers complicated questions about contracts. The answers are fine, but never better than fine. Customers complain, engineers rewrite the prompts again and again, and nobody says the obvious thing aloud, which is that the model they picked in the first week has become the ceiling of the whole product.

These look like opposite mistakes, but they are the same mistake. Neither team measured anything. One was guided by importance, the other by price, and neither importance nor price tells you which model can do the job.

That is the central idea of this part. Choosing a model is an engineering decision with inputs you can measure. And it is a decision you will make again and again, because new models arrive every few months. So the goal is not to find the right model once. The goal is to become the kind of team that can answer the question quickly every time it comes up.

## The family of four

At the end of 2026 there are four current models that matter for most work. From the smallest to the largest they are Haiku, Sonnet, Opus and Fable. Each has a version number. Right now those are Haiku 5.5, Sonnet 5.6, Opus 5.6 and Fable 5.2.

It is tempting to imagine them on a ladder, with each step better than the one below. That picture will mislead you. A better picture is a line with speed at one end and depth at the other. Haiku is the fastest, and it is built for large volumes of simple work: classification, pulling fields out of documents, deciding where a request should go. Sonnet is fast too, and it is described as the best combination of speed and intelligence. Opus is moderate in speed and is made for long pieces of work, such as coding tasks that run for many steps, and for serious knowledge work. The documentation recommends Opus as the place to start for most workloads if you are not sure. Fable is for the most demanding reasoning, and for tasks where a plan has to hold together over a very long time.

Let us put prices next to them, because the distances are surprising. Remember, these are prices for one million tokens. Haiku starts at ten cents for input and fifty cents for output. Sonnet costs two dollars for input and ten for output. Opus costs four and twenty. Fable costs eight and forty.

Listen to the pattern. Output always costs five times as much as input. From Sonnet to Opus the price doubles, and from Opus to Fable it doubles again. But from Haiku to Sonnet it multiplies by twenty. So the biggest step on the whole line is not at the top, where people argue about it. It is at the bottom. Moving a workload from Opus to Haiku makes it forty times cheaper. That is why the question "could Haiku do this?" is worth asking about every simple task you own.

## What the models have in common

Now some facts that may contradict what you remember from earlier generations.

First, all four models have the same context window. The context window is everything the model can look at in one request, and for all four it is one million tokens. They also share the same limit on output, one hundred and twenty eight thousand tokens. A few years ago you might have picked a bigger model because your documents did not fit into the small one. That reason is gone. If a document fits into Fable, it fits into Haiku. What remains is a better question, which is whether Haiku can think well enough about what it has read.

Second, all four models think before they answer when they judge that it is useful. This is called adaptive thinking. You do not switch it on. It is already on. On Fable, Opus and Sonnet you cannot even switch it off. Only Haiku allows that, and only at moderate effort settings. What you do control is how much the models tend to think, with a setting called effort. We will spend a whole section on it, because it is the most important dial you have.

If you come from older code, there is a trap here. The old way was to enable thinking yourself and give it a fixed budget, say ten thousand tokens. From the 4.7 generation onwards, that old form is rejected with an error. It is the first thing people run into when they update an old project.

Third, each model has a date after which it does not reliably know what happened in the world. For Opus 5.6 and Sonnet 5.6 that is October 2026. For Fable 5.2 and Haiku 5.5 it is June 2026. Anything later has to come from you, through search, through tools, or in the prompt itself.

And fourth, something that has nothing to do with intelligence but can stop a project completely. Some organizations have an agreement called zero data retention, which means Anthropic does not keep their requests. Opus 5.6 and Fable 5.2 require data to be kept for thirty days, unless the organization has been specially approved. Without that approval, the request simply fails. If you work for a bank or a hospital, ask about this on the first day, not the last. The usual alternative is Opus 5.5, which has no such condition.

## When to reach for Fable

Fable is the most capable of the four, and so it attracts exactly the wrong kind of reasoning. "This is our most important feature, so it should have our most powerful model." It sounds responsible, but it is only a feeling.

The documented advice is much more precise, and I would like you to remember it, because it is the kind of thing an exam loves. Use Fable for demanding reasoning and long running agent work, or when your evaluations on Opus, at a higher effort level, still fall short. Notice the order hidden in that sentence. You start on Opus. You measure. If the result is not good enough, you turn up the effort on Opus, which costs you one changed setting. You measure again. Only if that is still not enough do you move to Fable, and then you do it with numbers in your hand.

So Fable is an escalation, not a default. If somebody asks you why a system runs on Fable, a good answer begins with the words "we measured". An answer that begins with "because it is important" is not an answer.

Here is a way to feel the difference between the models without thinking about prestige. Ask how long a plan the model must hold in its head. Sorting a support ticket takes one glance. It is a Haiku task even if the ticket comes from your biggest customer. Restructuring an unfamiliar code base takes forty steps, and step thirty five has to remember why step four was done. That is an Opus or Fable task, even though every single edit along the way looks trivial. The importance of the work does not decide. The length and depth of the thinking does.

## When you cannot tell whether it is good enough

There is a hole in the advice I have just given you. It says, measure, and move up if the result falls short. But what if you cannot tell whether it falls short?

Say you are building a new library. Opus has written five thousand lines. The code is tidy, the tests are green, and it all looks right. You have a feeling that it may not be, and far too much to read before you could be sure. What now?

The tempting move is to run the whole thing again on Fable. But think about what you would have afterwards. Another five thousand lines that look right, the same doubt, and twice the price per token. When you cannot judge the result, a stronger model does not remove the doubt. So the first step is not to change the model. It is to make the result something you can judge. What follows is practical advice rather than documented guidance, so do not expect it in the exam.

Begin before the code exists. Write down five to ten things that must be true when the work is finished. What it does in the normal case, what it does with strange input, how it fails, and how fast it has to be. If it is a library, also write a short piece of the code that somebody would write to use it. If that code is awkward, the design is wrong, however clean the inside may be.

Next, make the volume smaller. Nobody can judge five thousand lines at once, but you can judge one interface, and then one module with its tests. Give your own attention to the parts that are expensive to change later: the public interface, the shape of the data, security, and anything that runs at the same time as something else. Let tests and tools carry most of the rest.

Then collect evidence that does not depend on your impression. Ask a fresh session, one that has seen the specification but not the code, to write tests. Build something small and real with the library. And ask another fresh session to break it. Do not ask, "Is this good?" You will get a polite opinion. Ask, "Find an input where this fails, and show me the failing test." A failing test is not an opinion.

Now you have something to decide with, and the kind of failure tells you what to change. If you find only a few small things, stop. It is good enough. If it does the wrong thing very neatly, the specification was unclear, and a stronger model will not repair that. If you find separate, ordinary bugs, fix them where you are and keep the tests. But if the specification is clear, and the reasoning still goes wrong in subtle ways, or every repair breaks something else, then you have found the limit. Turn up the effort on Opus, and if that is not enough, move to Fable.

One case is left. You have done all this, you still cannot tell, and a mistake would be expensive. Then use Fable, but on the risky part and not on everything. Let it examine the design, or review the work that Opus has done. A review usually needs far fewer tokens than writing the whole thing again. If Fable finds serious problems that you can reproduce, you have your reason to escalate. If it finds only trifles, that is not proof, but it is evidence that Opus was enough.

And sometimes it is sensible to start with Fable, when a wrong design would cost you weeks. Next to those weeks, the difference in price is small. That is not the same as choosing it because the work is important. You are paying for one hard decision, and you can say which one it is.

## Names that do not move

Every request you send names a model, and that name is a small string of text. It looks like a boring detail. It has caused real outages, so let us get it right.

From the 4.6 generation onwards, the names have no date in them. You simply write claude, opus, five, six, with hyphens between. Older models had a date at the end, for example the twenty ninth of September 2025 for one version of Sonnet 4.5.

Now, most engineers have been trained by other software to be suspicious of a name without a date. It looks like a label that says "latest", and labels that say "latest" can move. You go home on Friday with one version and come back on Monday to another. So people see the name without a date and assume it is such a moving label.

It is not. This is the point that is misread most often, so I will say it slowly. For models from 4.6 onwards, the name without a date refers to one fixed version. The weights behind it do not change. If a better model comes out, it gets a new name. The string you wrote today will mean the same model in six months.

For the older models it was the other way round. The short name without a date was a real alias, and it could move to a newer version. The long name with the date was the fixed one. So if somebody shows you code with an old model in it, say Sonnet 4.5 without a date, and asks whether it is pinned, the answer is no. If they show you Opus 5.6 without a date, the answer is yes. Same shape, opposite meaning, and the generation decides.

## Why fixed names are worth having

What do you gain from a name that does not move? Mostly this: an upgrade becomes something you do, not something that happens to you. Going from Opus 5.5 to Opus 5.6 is a change in a file. Somebody reviews it. You can send five percent of the traffic to the new model and watch. If something looks wrong, you change the string back. Nothing about your product shifts while you are asleep.

There is a limit to this promise, and honest engineers mention it. The weights are fixed, but the service around them is not. Requests are routed through machines, safety checks are updated, software is improved. So a model with the same name can, now and then, behave a little differently. If something that was stable begins to drift, and you changed nothing, do not start rewriting your prompt. Suspect the surroundings, and run your evaluations again. A fixed name together with a good set of tests is the complete protection. A fixed name alone is only half of it.

One practical habit. If you use Claude through a cloud provider, the same model has a slightly different spelling there. Amazon Bedrock puts the word anthropic in front, and for the newest models a routing word such as global in front of that. Google Cloud attaches the old dates in its own way. None of this is difficult, but it is irritating when it is spread across thirty files. Keep all model names in one place in your configuration. The day you need to change them, you will be glad there is one place and not thirty.

There is also a small service called the Models API, which will tell your program which models exist, how much input and output each allows, and what each can do. It even has a field that says which line a model belongs to, such as Opus or Haiku. Use that field if you need to group models. Do not try to cut the name into pieces and guess, because the naming pattern has changed before and can change again.

## The temptation of the big window

A window of one million tokens is a wonderful thing, and it invites one particular mistake. If everything fits, why not put everything in?

Imagine you hire a very good consultant for one afternoon. You could give them the three pages that matter. Or you could give them the whole archive, forty boxes, and say, "It is somewhere in there." The consultant may well find it. But you will pay for the reading, you will wait for the reading, and the chance that something is overlooked goes up.

There are three separate costs hidden here, so let us take them one at a time.

The first is money, and it is simple. On most models there is no penalty price for long prompts. The nine hundred thousandth token costs the same as the first. But it does cost. Nine hundred thousand tokens on Opus come to three dollars and sixty cents before the model has written a single word. That may be fine once. Now remember that a conversation sends its whole history with every turn. Unless it is cached, you pay those three dollars and sixty cents again on the next turn, and again on the one after that.

The second cost is time. The model has to process the whole prompt before the first word of the answer appears. The longer the prompt, the longer the silence at the beginning. A person on the other side of the screen feels every second of it.

The third cost is attention, and it is the one people forget. Finding one relevant clause among eight hundred thousand tokens of standard legal text is a harder task than reading the three relevant clauses. So a good search step that reduces eight hundred thousand tokens to twenty thousand usually improves the cost and the quality at the same time. That is rare in engineering. Normally you trade one for the other. Here you often get both.

So what is the big window for? Think of it as headroom. A long agent run collects tool results, decisions and files as it goes, and it really does need room to grow. That is what the window is for. It is not a replacement for finding the right document.

## The step in Haiku's staircase

I said that on most models there is no penalty for long prompts. There is one exception, and it is a sharp one. It is Haiku 5.5.

Haiku has two price levels, and the border between them is one hundred thousand input tokens. Up to that border you pay ten cents for a million input tokens and fifty cents for output. Above the border you pay fifty cents for input and two dollars and fifty cents for output. Everything becomes five times more expensive.

Now comes the part that catches people. The higher price does not apply only to the tokens above the border. It applies to the whole request. Think of a car park where the first two hours cost one coin each, but if you stay two hours and one minute, every hour of your stay is suddenly billed at five coins. That is how this works. A prompt of one hundred thousand tokens costs one cent to read. A prompt of one hundred and one thousand tokens costs about five cents. You added one percent more text, and the bill multiplied by five.

And the cached part of the prompt counts too. You might think, most of my prompt is in the cache, so the real size is small. For the price border it makes no difference. All input counts, cached or not.

Here is how this looks in life. A company extracts data from contracts with Haiku. For months it costs almost nothing. Then they win a new client, whose contracts are about forty percent longer than the old average. Somebody opens the monthly bill and the cost of reading each document has gone up by a factor of seven. Forty percent more text, seven times the price. It looks like a bug. It is just the step in the staircase. The average prompt used to be one hundred thousand tokens, right at the border, and now it is one hundred and forty thousand. The price of each token is five times higher, and there are more of them.

The lesson is not to avoid Haiku for long documents. Even above the border it is much cheaper than Sonnet. The lesson is to know your numbers. Measure how long your prompts are, not only on average but across the whole range, and know what share of them falls above one hundred thousand.

## Four kinds of tokens, four prices

When somebody asks what a request costs, most people multiply the number of tokens by the price and feel finished. Then the real bill arrives and it is four times higher. The reason is almost always that there is no such thing as the price of a token. There are four.

The first is ordinary input. That is the baseline.

The second is output. It costs five times as much as input, on every model in the family. And thinking counts as output. When the model reasons for two thousand tokens and then gives you an answer of two hundred, you pay for two thousand two hundred tokens at the output price. The thinking may not even be visible to you, because the current models hide it unless you ask for a summary. You still pay for it.

The third is writing to the cache, and the fourth is reading from the cache. These two need a short explanation.

Caching means that the beginning of your prompt is stored on Anthropic's side for a while, so that the next request with exactly the same beginning does not have to be processed again. Storing it costs a little more than normal input: one and a quarter times the normal price if you store it for five minutes, and twice the normal price if you store it for an hour. Reading it back is where the reward comes. On Haiku, and on most older models, a cached token costs one tenth of the normal price. On Opus and Sonnet 5.5 and 5.6 it costs one twentieth. On Fable 5.1 and 5.2 it costs one fortieth.

Take Opus. A million fresh input tokens cost four dollars. A million cached ones cost twenty cents. Now think of an agent that takes thirty turns, and on every turn sends the same long instructions and the same long list of tools. Without the cache you pay the full price thirty times. With the cache you pay a bit more than full price once, and then a twentieth of the price twenty nine times. For agents, caching is not a clever optimization to add later. It decides whether the project makes financial sense at all.

How quickly does it pay off? The five minute cache is already cheaper if the content is read once. The one hour cache needs two reads.

There are a few rules. The prompt has to be long enough, and for all four current models long enough means five hundred and twelve tokens. If it is shorter, it is processed normally, and nobody warns you. There is no error. You can place up to four markers in a request that say "store everything up to here". And the order matters. Tools come first, then the system prompt, then the messages. If you change something early in that order, everything after it has to be stored again. So a small edit in the description of one tool throws away the cache for the instructions and the whole conversation. Put the things that never change at the front, and the things that change with every request at the very end.

## The half price door

There is a fifth price, if you like, and it is a discount. It is called batch processing, and it costs half. Half for input, half for output, the same models, the same quality.

What do you give up? Only time. You hand over a large pile of requests, up to one hundred thousand in one batch, and you collect the results later. Most batches are ready within an hour, but there is no guarantee. If something is still not finished after twenty four hours, it expires. The results stay available for twenty nine days.

There is a beautifully simple rule for deciding when to use it. Ask whether a human being is waiting for the answer. If somebody is sitting in front of a screen, do not use a batch. If nobody is waiting, use one.

Once you have this rule in your head, you start to see such work everywhere. Summaries that are produced every night. Old records that have to be enriched. Test runs. Classifying an archive of documents. In most companies these jobs run at full price, through the same path as the live product, for no better reason than that the live path was already there. Somebody copied the code. Moving such a job to a batch is one of the very few changes that saves half the money with no effect on quality. You can even combine it with caching, and the discounts add up.

Suppose you have a job that writes summaries for four hundred thousand old records every night, and you want to save money without any loss of quality. You could lower the effort, but that touches quality. You could move to a smaller model, but that touches quality too. You could add caching, which helps only if the requests share a long beginning. The batch gives you half, for certain, for everything. That is the first thing to do.

A few smaller price rules, so that you have heard them once. If you insist that your data is processed only in the United States, everything costs ten percent more. Regional endpoints on Amazon and Google also carry a ten percent surcharge compared with the global ones. And there is a fast mode, which produces output up to two and a half times faster for double the price. Fast mode is not available for every model on every platform, and it cannot be combined with batches, which makes sense. You would be paying extra for speed and accepting a discount for waiting.

## What a review bot costs

Let us use these prices on something that you might build yourself. Your team wants a bot that reads every pull request and comments on it. There are three hundred a day. Each request contains twenty thousand tokens that are always the same, your guidelines and a description of the architecture, and on average ten thousand tokens of changes. The answer, with the thinking, is about three thousand tokens. You use Opus.

Without a cache, the input costs twelve cents and the output six. That is eighteen cents for a review, and fifty four dollars a day. Now you put the guidelines at the front and store them. As long as the reviews come often enough to keep the cache alive, those twenty thousand tokens cost less than half a cent. A review now costs about ten cents, and the day a little over thirty dollars. You changed the order of the text and added one marker.

Look at what is left. More than half of it is now the output. So if you want to save more, the next question is not how to shorten the guidelines. It is whether every change needs the same thoroughness. A corrected typing error in the documentation does not.

And then one morning a single review costs more than four times as much as the others. Somebody has updated a dependency, and the change contains a lock file with ninety thousand tokens that no human being has ever read. Leave generated files out before you send anything. It is one line in your program, and it makes the reviews better as well, because the four lines that matter are no longer buried under nine thousand that do not.

If in addition you want a slow, careful search for security problems through the entire code base every night, nobody is waiting for it. That one goes into a batch, at half the price.

## Effort, the dial that matters most

Now to effort. It is a setting with five levels: low, medium, high, extra high, and max. You send it with your request, and it tells the model how thoroughly to work.

I say thoroughly and not cleverly, because effort touches everything the model produces. At a higher level it thinks longer, but it also makes more tool calls, checks its results more often, and may explain more. At a lower level it thinks less, uses fewer tools, and comes to the point.

If you say nothing, the model uses its own default. Opus 5.6, Sonnet 5.6 and Haiku 5.5 start at medium. Fable 5.2 starts at high. This is worth remembering for a reason that I will come back to: the defaults have changed between versions. Sonnet 5.5, the version before the current one, started at high. If you change only the name of the model, and never set the effort yourself, you change the effort as well, without noticing.

So here is a habit. Always write the effort level down explicitly, even if you want the default. Then it is your decision, visible in your code, and it does not change when a model changes.

What does a level guarantee? Less than people expect. Effort is a signal, not a contract. Even at max, the model may look at a trivial question and answer without thinking. Even at low, it may think a little about something hard. So never write code that assumes the first part of a response is a thinking block. Sometimes it will not be there.

And now the opposite misunderstanding, which costs money. People hear that thinking is adaptive, and conclude that they can leave the dial at max all the time, because on easy questions the model will relax by itself. It relaxes a little. A simple lookup at max does use less thinking than a mathematical proof at max. But the dial moves the whole range. By choosing max you have told the model that thoroughness matters more than time and money, and it believes you. So on an easy question it thinks more than needed, makes an extra tool call to be sure, and writes a longer reply. It is like telling a careful employee, "Take all the time you need, this must be perfect," and then handing them a form with two fields. They will fill in the form. Then they will check it three times. If the work is simple, say so by setting the effort low.

## When thinking is worth paying for

When does a high effort level earn its price? When the task has several steps that depend on each other, and when there is a right answer that can be reached by reasoning. Working out why a system failed from the logs of four different services. Building a timetable with many conditions. Writing code that has to respect several rules at the same time. In such work an early mistake poisons everything after it, and time spent thinking is well spent.

And when does it not? When the answer is a transformation of what is already on the page. Extracting fields from an invoice. Putting a ticket in a category. Changing a format. Translating. Summarizing. There is nothing to derive. For work like that, a small model at low effort often does as well as a large model at high effort, for a tiny part of the cost.

You can test yourself with one question. Is the answer already in the text, waiting to be picked up? Or does it have to be worked out? Pick it up with low effort. Work it out with higher effort.

There is also an order for trying things. If a model thinks too much and your answers are too slow, people like to add a sentence to the prompt, something like "answer directly, do not overthink." Sometimes it works. Often it depends on the exact words. The effort setting was built for this purpose, so turn the dial first, and edit the prompt afterwards if you still need to.

## Four surprises about thinking

Let me give you four facts about thinking that surprise people in production. Each has cost somebody an afternoon.

The first. The limit on output, which is called max tokens, covers the thinking and the answer together. Suppose you allow four thousand tokens, because your answers are never longer than one thousand. Then somebody raises the effort. The model now thinks for three thousand nine hundred tokens and has one hundred left for the answer. You receive half a sentence, or nothing. There is no exception and no red light. The request succeeded. Only a small field, the stop reason, says that the limit was reached. When you see that, ask whether these requests really needed the thinking. If yes, raise the limit. If no, lower the effort.

The second. You may pay for the same thinking more than once. On recent models, thinking from earlier turns stays in the conversation, and the whole conversation is sent as input on every turn. So the reasoning from turn three is still being read, and still being billed, at turn thirty. If your input tokens are growing faster than the visible conversation, that is usually the explanation. The usage report shows you how many thinking tokens each response produced, so you can see it for yourself.

The third. Changing the effort in the middle of a conversation breaks the cache. The effort level is written into the prompt behind the scenes, so a new level means a different prompt, and a different prompt does not match what was stored. Picture a team with a well cached chat assistant. Somebody has a good idea: use high effort for hard questions and medium for the rest. The next day the cache hit rate falls through the floor and costs go up. Nothing is broken. They are simply switching the prompt back and forth. The fix is to keep one level for the whole life of a cached conversation. If you truly need a change for a single message, the newest models have a beta feature that carries the effort inside a message and leaves the stored part alone.

The fourth. In long tool loops, the model often does not think on every turn, even at a high level. If turn twelve only reads the result of a file search, it may just continue. So when you estimate the cost of a run with thirty turns, do not multiply the first turn by thirty.

## The old way of thinking budgets

I promised to mention older answers where the exam might still expect them, and here is one. On models before 4.6, you enabled thinking yourself and gave it a budget in tokens. The smallest budget was one thousand and twenty four. The budget had to be smaller than max tokens. For hard tasks people started at sixteen thousand or more, and for budgets above about thirty two thousand the advice was to use batches, because the requests ran so long that connections timed out.

If you move such code to a current model, you remove the budget, choose adaptive thinking or simply leave the setting out, and set an effort level. You also remove an old beta header that used to allow thinking between tool calls, because that now works by itself. Expect the cache to miss once after the change. And expect the behavior to change too, because a fixed budget used to think on every request, and an adaptive model decides each time.

What you must not do is keep both. You cannot leave the old budget in place and add the new setting next to it. The old form is precisely what gets rejected.

## Quality, speed and cost

People often draw a triangle with quality, speed and cost at the corners, and say that you can have two of the three. As a first approximation it is honest. But it makes the choice sound more hopeless than it is, because it suggests there is one dial and you are fighting over its position. In fact you have at least five levers, and they pull in different directions.

A larger model gives you a higher ceiling of quality, more slowly and for more money. More effort gives better results on problems with many steps, and also costs time and money. Those two are the levers everybody thinks of, and they are the only two that behave like the triangle.

Now the other three. Caching does nothing to quality. It makes the first word appear sooner, and it makes repeated content dramatically cheaper. Batches do nothing to quality either. They cut the cost in half and give up speed completely. And a smaller prompt, made smaller by a good search step, is often better, faster and cheaper all at once.

So the sensible order is to use the free levers first. Is the repeated part of the prompt cached? Is the work that nobody waits for in a batch? Is the prompt full of things the model does not need? Only when these are done should you start trading quality for money by changing the model or the effort.

## The silence before the first word

Speed has a detail that the triangle hides. Two systems can both need four seconds for an answer, and one feels broken while the other feels quick. The difference is when the first word arrives.

There are two clocks. The first measures the silence until the first word appears, and engineers call it time to first token. The second measures until the last word. A developer who looks at an empty panel for four seconds wonders whether the button worked, and presses it again. A developer who sees the first sentence after half a second starts to read, and hardly notices that the rest takes four seconds to arrive.

Streaming is what stops the first clock early. The answer is sent in pieces while it is being written, and not held back until it is complete. The rule is the one you know from batches, turned around. Is a human being watching? Then stream. Is the answer going to a program that needs the whole thing before it can check it? Then streaming gains you nothing.

Here is the case that surprises people. A team builds an assistant inside their editor that explains a piece of code. They stream the answer, and it still feels slow. They measure, and the silence is three seconds. The cause is not the network. The requests run at high effort, so the model thinks for three seconds before it writes anything, and the thinking is not shown. For a quick explanation that is the wrong setting. They lower the effort for this one feature, and the first word arrives in under a second. Where the thinking really is needed, show the user that work is going on, or ask for the summary of the thinking and show that.

So when you measure speed, measure both clocks. And do not look only at the average. Look at the slow end, at the one request in twenty that takes longest, because that is the one people remember. None of this is special to Claude. It holds for every model that streams.

## Matching the model to the work

Let me go through some typical jobs, so that you can hear how the pieces fit together.

You sort a large number of tickets by topic. Start with Haiku at low effort, and keep an eye on that border of one hundred thousand tokens.

You pull structured data out of documents. Haiku again, at low or medium. Check the result with a program, and when the check fails, send the document to a stronger model.

You have a chat assistant that talks to customers and uses a few tools. Start with Sonnet at medium. Cache the instructions and the tool definitions, because they are the same on every turn.

You have an agent that works on code for a long time. That is Opus, at medium or high. This is exactly what Opus is described as being for.

You have very hard reasoning, and Opus has been measured at higher effort and still does not reach the goal. Now Fable, at high.

You enrich an archive every night. Haiku or Sonnet at low, in a batch, without discussion.

And you run evaluations. Here there is a trap. It is tempting to run the tests on a cheaper model. But then you are testing something you do not ship. Use the same model and the same settings as in production. The way to save money is the batch, because nobody is waiting.

These are starting points, not results. The two classic errors are still the two teams from the beginning of this part. If you choose by looking at public benchmarks, you will end up with Opus on jobs where Haiku could not be told apart from it. If you choose by looking at the price list, you will end up with Haiku on jobs that need many steps of reasoning, and the retries, the human corrections and the mistakes that slip through will cost much more than the tokens you saved. The way out is the same in both cases. Take a small set of real examples from your own traffic. Decide what a good result means. Run the candidates against it. It takes an afternoon, and it replaces a month of opinions.

## The same question at your own desk

Let us play this through with the work of a developer, because there you can feel the difference yourself.

You want a commit message for a change of thirty lines. The answer is on the page. Haiku at low effort does this very well.

You want to rename a term in sixty files. It is a lot of work, but none of it is difficult, and the compiler tells you when something was forgotten. Sonnet is enough. The number of files says something about the length of the task, and nothing about its difficulty.

You want to add an endpoint that looks like the twenty endpoints you already have. Sonnet, or Opus at medium. There is a pattern to follow, and there are tests to check it.

Now the other kind. Two services sometimes lose an order between them, about once in ten thousand. The change at the end may be a single line. But to find it, somebody has to keep the sequence of events in both services in mind, including the case in which one of them restarts at a bad moment. That is Opus at high effort, and if you have seen it fail there, Fable.

Or you have to decide how to split a database that has become too large. Not much code, perhaps none at all today. But every later piece of work rests on this decision. High effort is worth its price here, even though the result is only a page of text.

So do not look at the number of lines. Look at two things. How many facts must be held together at the same time? And how quickly would I notice a mistake? If the compiler tells you in ten seconds, you can afford a cheap attempt. If a customer tells you in three months, you cannot.

## Sending each request to the right desk

So far we have talked as if a product had one kind of request. Real products rarely do. Think of the front desk of a hospital. Most people who walk in need directions, a form or an appointment. A few need a doctor right now. Nobody would propose that every visitor should be seen by the chief surgeon, and nobody would propose that the person at the front desk should perform the operations. You put someone quick at the front, and you make sure the hard cases travel on.

That is routing. In most applications it saves more than any other single change, because it does not ask you to pick one model for everything. There are three common ways to do it.

The first way is to let the cheap model try, and check the result. If the check passes, you are done. If it fails, the expensive model gets the request. This is lovely whenever a program can tell right from wrong. The data has to match a schema. The code has to compile. The sums on the invoice have to add up. The value that was extracted has to appear somewhere in the document. The check costs nothing and it does not have opinions.

Let us do the sum once, slowly. Haiku costs ten cents for a million input tokens, Opus four dollars. Say nine requests out of ten pass the check. Every request pays for Haiku, so that is ten cents. One in ten also pays for Opus, and a tenth of four dollars is forty cents. Together that is fifty cents, instead of four dollars for sending everything to Opus. One eighth of the price, and every answer that leaves the system has passed the same check.

The second way is to ask the cheap model how sure it is. It gives an answer and adds, in effect, "I am not confident about this one." You pass those on. This is easy to build, but it rests on the self knowledge of a small model, and that is not a strong foundation. The danger is not the answer marked as uncertain. The danger is the answer that is wrong and marked as certain. Before you trust this method, measure how often that happens.

The third way is to classify first. A quick call looks at the request and decides which path it takes. Each path can have its own prompt, its own tools and its own model. It costs an extra round trip, so it adds a little delay. It is the right choice when your requests differ in kind and not only in difficulty. A refund and a technical question do not need a weaker and a stronger version of the same assistant. They need two different assistants.

## The number that tells you if a router works

A router has one vital sign, and it is the escalation rate. That is the share of requests that the cheap model could not finish.

Why does it matter so much? Because every escalated request is paid for twice. First the cheap attempt, then the expensive one. So for each pair of models there is a point where the router stops saving money and starts wasting it. And that point depends on the difference in price. If the cheap model costs half as much as the expensive one, as Sonnet does compared with Opus, the point is at one half. As soon as more than half of the requests escalate, you would be better off without the router. If the cheap model costs a fortieth, as Haiku does, almost everything would have to escalate before you lose money. But long before that you lose something else. Every escalated customer waits for two answers.

Here is the story that goes with it. A team puts Sonnet in front of Opus. In the first week eight percent of the requests escalate, and everybody is pleased. Then life goes on. A new customer sends messier documents. Somebody makes the validation a little stricter. Three months later the rate is fifty five percent, the total bill is higher than before the router existed, and nobody has noticed, because the dashboard shows the number of requests, the errors and the speed, and all of these look healthy. Put the escalation rate on the dashboard on the first day. It is the first thing to check when a router disappoints.

And one detail for later. Caches belong to one model. If both models receive the same long instructions, each needs its own cache marker, because Opus cannot read what Haiku has stored.

## When the provider does not answer

A router decides where a request goes when everything works. You need one more decision, for the afternoon when something does not. A region has an outage. A burst of traffic runs into your rate limit. The service is overloaded for ten minutes. If your whole product hangs on one endpoint, your product stops with it.

Here is how that looks. A team runs a support assistant on Opus, directly through Anthropic. One Thursday the requests begin to fail with a message that the service is overloaded. Their code tries again at once, three times, without waiting. So every customer request has become four requests, and the team is adding to the very load that causes the problem. After twenty minutes somebody switches the assistant off by hand.

What was missing is a small piece of ordinary code around every call. On a temporary error it waits a moment and tries again, and it waits longer each time. After two or three attempts it stops knocking on the same door and goes to a second one. The second door can be the same model through a cloud provider, such as Amazon Bedrock or Google Cloud. It can be another model of the family. It can even be a model from another company. This is one of the habits that are not special to Claude, and it works the same with every provider.

The trap is that a second door which nobody has tried is not a second door. The prompt that works well on your first model may lean on something that the second one does not have, a particular setting, a header, a format that only one model follows reliably. Then the fallback exists on the diagram, and it is locked on the afternoon you need it. So keep the main prompt plain. Run your evaluations against the fallback once a month, on a quiet day. And write into your logs which model really answered. Otherwise the fallback switches on during a Friday night and stays on all weekend, and on Monday nobody can explain why the answers were weaker and the bill was higher.

This is practical advice, and you should not expect it in the exam. But it is the difference between an outage at your provider and an outage at your company.

## What does a finished job cost?

Now I want to replace a number that everybody quotes with a number that almost nobody measures. Everybody quotes the price of a token. The number that matters is the cost of one job, finished and correct.

The two can point in opposite directions. Let me show you the four things that push them apart.

The first is retries. If a model fails three times out of ten, and you simply try again until it works, you need about one point four attempts for each success. So the true price is about forty percent higher than the list says.

The second is the length of the output, including thinking. A model that thinks for two thousand tokens before an answer of two hundred produces eleven times as many output tokens as a model that answers at once, even though the price list shows the same rate for both.

The third is the number of turns, and in agent work it is by far the strongest. Every turn sends the whole conversation again. So the conversation grows, and you pay for all of it each time. Imagine carrying stones up a hill, where on each trip you must carry all the stones from the earlier trips as well. Ten trips are not twice as heavy as five. They are almost four times as heavy.

So take a job that Sonnet finishes in twenty five turns and Opus finishes in eight. Opus costs twice as much for each token. But over twenty five turns, Sonnet has to read roughly ten times as many tokens as Opus does over eight. The expensive model is several times cheaper. The team that looks only at the price list will never discover this. They will even be proud of their choice.

Be careful not to turn this into a new superstition, though. With Haiku against Opus the gap in price is forty to one, and a difference in turns may not be enough to close it. The point is not that big models are secretly cheap. The point is that you cannot know until you count.

The fourth thing is people. If someone has to check every result of the cheap model, five minutes of that person's time costs more than all the tokens involved. At that moment the price of tokens has stopped mattering.

So here is what to record for each job. Which model, and at which effort. The full usage report, with the cached tokens and the thinking tokens listed separately. The number of turns. Whether it escalated. And how it ended, because a cost without an outcome tells you nothing. Then divide the money by the number of successful jobs.

Teams that do this usually find one of two things. Either there is a workload where a smaller model is just as good, and nobody ever tried. Or there is an agent where a bigger model is cheaper, because it gets to the end sooner. Neither can be seen from the price list.

## The bill that nobody could explain

One more story about cost, for the day when you answer for a team and not only for a program.

Four months after the first feature with Claude goes live, the finance department forwards an invoice. It has doubled. Which team caused that? Nobody can say. Every service uses the same key. The usage export can be broken down by key and by model, and since there is only one key, it shows one long line.

It takes less than a day to prevent this, and the right day is in the first week. Give every service and every environment a key of its own, so that the export does the separating for you. And in your own logs, put three labels on each request. Which feature made the call, which team owns that feature, and which customer it was for. Then you can answer the questions that always come. What does this feature cost for each customer who uses it? Is there a customer who costs more than they pay? And what changed last Tuesday?

Then add limits that act, and not only numbers that report. A limit for each job, so that an agent walking in a circle stops after two dollars. A limit for each customer for each day, in your own code, so that one customer's script cannot use up what belongs to everybody. And an alert when a key has used half of its month, so that the surprise comes on the twelfth and not with the invoice.

And when you plan a feature, ask what it may cost each time it is used. If the answer is two cents, that number decides the model, the effort and the size of the prompt before anyone has written a line. A feature that reads a whole contract on Opus at high effort does not cost two cents. It is better to find that out at the whiteboard than on the invoice.

## The dial that disappeared

If you have used language models for a while, you know the setting called temperature. A low temperature made the model choose the most likely words, so the output became steady. A high temperature allowed less likely words, so the output became more varied. There were two related settings, called top p and top k. For years, turning the temperature down to zero was the first thing anybody did when they wanted reliable output.

On current models that dial is gone. From the 4.7 generation onwards, setting any of the three to something other than the default produces an error. The current Python library does not even know the parameters any more, so your program stops before it has sent anything. And in the newest version of the API, all three are rejected for every model.

So what do people do now, who used to rely on them? If you wanted steady, predictable extraction, describe the format precisely, show an example, use structured output, which holds the model to a schema, and check the result with a program. That was always the better solution. A low temperature never made an answer right. It only made the same answer come back more often, including the same wrong answer. If you wanted variety, ask for it. Request five very different ideas in one response. And if you were turning the temperature to tune your quality, that axis no longer exists. The axis you have now is effort.

Because the exam guide dates from July 2026, a question might still treat temperature as a living setting. So know both things. Know what temperature means, which is how random the choice of each word is, and that it has nothing to do with truth or depth of reasoning. And know that in current production code you leave it out.

## Every model retires

The last topic in this part is about endings. Models do not live forever, and a product built on them has to survive their retirement.

There are four stages in the life of a model. Active means supported and recommended. Legacy means it still works, but it no longer gets updates and may be deprecated later. Deprecated means it still works, but there is now an official replacement and a date on which it ends. Retired means it is over. Requests to a retired model fail.

How much warning do you get? For publicly released models, at least sixty days. The notice arrives by email to customers who are using the model, and it is published in the documentation.

Is sixty days a lot? It depends entirely on what you have prepared. Take a real example. Opus 4.5 was deprecated on the twenty third of November 2026 and retires on the twenty second of January 2027. That is sixty days exactly, and the holidays are in the middle. For a team that has its model names in one place and a set of tests that runs in an afternoon, this is a quiet Tuesday. For a team that has neither, it is a crisis with a New Year's party in it.

Sonnet 4.5 has already gone through this. It was deprecated at the end of September and switched off at the end of November. One thing to note is that these dates apply to the platforms that Anthropic runs itself. Amazon Bedrock, and the version of Google Cloud that Google manages, keep their own calendars. If you use several clouds, you have several calendars to watch.

## A migration without drama

Let me tell you about an outage. An internal tool has been running for eight months. Nobody touches it, because it works. One morning every request fails. There were no alerts. The team looks at the network, the keys, the database. After two hours somebody reads the error message properly. The model does not exist any more.

How could this happen, when there were sixty days of warning? The email went to an address that nobody reads. The engineer who built the tool had moved to another department. The company did not know that the tool existed, let alone which model it called. Notice what the cause was not. It was not a moving alias. A moving alias gives you slightly different answers. It does not give you total silence.

So the first step of a good migration is an inventory. The Claude Console can export your usage as a file, broken down by key and by model. Read it. It will show you the forgotten night job and the little tool that belongs to nobody. That is where old model names live.

The second step is to bring all model names together in one configuration. The third is to keep a set of tests that measures what your application really cares about, and that you can run against a new model in an afternoon. If you do only one of these things, do this one. Without it every migration is a leap in the dark.

The fourth is to move early. Deprecated models are documented as likely to be less reliable than active ones, so waiting until the last day costs you quality even before the end.

The fifth is to expect different behavior and not only a different name. I mentioned the defaults. When you go from Sonnet 5.5 to Sonnet 5.6 and change nothing else, the default effort falls from high to medium. Opus went through the same change earlier, after Opus 5. A team swaps one string, sees weaker results on hard questions, and concludes that the new model is worse. It is not worse. It was asked to think less, and nobody noticed that it had been asked. Even if you set the same level by name, medium on one model is not the same amount of thinking as medium on another. So test the levels again.

The new models are also stricter in places. Opus 5.6 and Sonnet 5.6 will refuse a request if you have edited earlier parts of the conversation, and we will come back to that when we talk about agents.

And the sixth step is to go gradually. A new model is a new name, so you can send a small part of the traffic there, compare, and go back if you need to.

The teams for whom this is painless have made it boring on purpose. A model change is a change of one setting and one test run. The others find out from an error message on a Monday morning.

## A search through your own repository

Because you are a developer, let me tell you what the first hour of such a migration looks like. You search your repository for the word claude. You expect one hit, in the configuration. You find nine.

One is in the configuration. One is a default value in a function, in case the configuration is empty. One is in the settings for the test environment, and it is two generations old, so your tests have been testing something else all year. One is in the build pipeline, where a small script writes the release notes. One is in a notebook of a colleague. And four are in test data, where they do no harm.

Then you search for the things that newer models do not accept any more. A temperature that somebody set to zero. A thinking budget. A conversation that ends with the beginning of an answer. A forced tool, which we will come to in the part about tools. Each of these turns into an error on the first request, and that is almost friendly, because you notice it.

The last search is for something that gives you no clear error at all. Somewhere in the code, somebody takes the first block of the answer and treats it as the text. That was fine as long as the text always came first. With a model that thinks, the first block can be the thinking. So the program finds no text, and shows the customer an empty answer. Do not take the first block. Take the blocks whose type is text.

An hour for the search, and an hour for the repair. If you put all of it behind one function in your own code, the next migration is a change in one place.

## What to remember from part one

Let us gather the important things.

When you choose for your own work, do not count the lines. Ask how many facts must be held together, and how quickly you would notice a mistake.

Four models. Haiku 5.5 for speed and volume. Sonnet 5.6 for balance. Opus 5.6 as the recommended place to start. Fable 5.2 as the escalation, when Opus at higher effort has been measured and is not enough.

If you cannot tell whether a result is good enough, make it possible to judge before you change the model. Write down what must be true, look at small pieces, and ask for failing tests instead of opinions.

Prices for a million tokens of input: ten cents, two dollars, four dollars, eight dollars. Output is always five times the input, and thinking is billed as output.

All four have a window of one million tokens and can write up to one hundred and twenty eight thousand.

Haiku has a border at one hundred thousand input tokens. Above it, the whole request costs five times more, and cached tokens count toward the border.

Writing to the cache costs one and a quarter times the input price for five minutes, and twice the price for one hour. Reading costs a tenth on Haiku and most older models, a twentieth on Opus and Sonnet 5.5 and 5.6, and a fortieth on Fable 5.1 and 5.2. The prompt must have at least five hundred and twelve tokens. You can set four markers. The order is tools, then system, then messages.

A batch costs half. Up to one hundred thousand requests, usually done in an hour, expired after twenty four. Use it whenever no human is waiting.

Effort has five levels: low, medium, high, extra high and max. The default is medium on Opus, Sonnet and Haiku, and high on Fable. Set it explicitly. Changing it in the middle of a conversation breaks the cache.

The output limit covers thinking and answer together. A cut off answer comes with a stop reason, not with an error.

From 4.6 onwards, a model name without a date is a fixed version. Before 4.6, a name without a date was an alias that could move.

Temperature, top p and top k are gone on current models. Use clear instructions, structured output, validation and effort.

A router is judged by its escalation rate. A model is judged by the cost of a finished, correct job.

Stream whenever a human is watching, and measure the time to the first word as well as the time to the last. Around every call, retry with growing pauses and then fall back to a second path, and test that path before you need it.

Give each service its own key, label each request with its feature, team and customer, and set limits for each job and each customer. Then a bill can be explained.

And a retirement comes with at least sixty days of notice. Be the team that needs only one afternoon.
