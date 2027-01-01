# Part Eight. Evaluation, Testing and Debugging

Imagine you run a restaurant, and you want to know whether the soup is good.

If you ran a screw factory, this would be easy. A screw has a length. You measure it. It is either right or it is wrong, and tomorrow the same screw has the same length.

But the soup is a little different every day. Today there is a bit more salt, tomorrow the carrots are sweeter. Two bowls are never identical, and both can be excellent. If you wrote down the recipe down to the last molecule and rejected every bowl that differed from it, you would throw away good soup all day. And if you simply said, "Soup is a matter of taste, it cannot be tested," then one day you would serve something terrible and only learn about it from the empty tables.

So what do good restaurants do? They taste. Regularly, many bowls, with a clear idea of what they are looking for. Is it hot? Is it salty enough? Does it taste of what is on the menu? They do not ask whether this bowl is identical to yesterday's. They ask whether the bowls are good, and how often.

That is the step from testing to evaluation, and this last part is about it. Everything we have talked about, choosing models, building agents, writing prompts, all of it contained the words "measure it". Now you will hear how.

## Why the old tests break

In normal software, a test says: for this input, I expect exactly this output. That works because the program does the same thing every time.

A language model does not. Ask it twice for a summary, and you get two different summaries, and both may be right. If your test compares the text letter by letter, two things happen. It fails all the time, for reasons that interest nobody. And, what is worse, it can pass although the quality is bad. After a few weeks the team ignores the red lights, and at this point the test is worse than none.

What takes its place is called evaluation, or eval for short. You take many inputs and not one. You decide for each how it will be judged. And you look at the overall result: how often was it good? Then you compare this number with the number of the previous version.

A test says pass or fail. An evaluation says ninety one percent, and last week it was ninety four. This second sentence contains more information than a hundred green lights.

But please do not throw away your normal tests. Around the model there is a lot of ordinary code. The part that reads the answers. The check of the schema. The tools. The permissions. The retries. All of this does the same thing every time, and for all of this the classic tests are exactly right. So: test the code around the model in the old way, and test the behavior of the model with statistics.

## What does good mean?

Before you can measure, you have to know what you want. This sounds so obvious that nearly everybody skips it.

Here is what usually happens. A team builds a prompt, tries out a few examples, finds the results convincing, changes something, tries again, and finds it better. Better than what? They do not know exactly. After three weeks they have optimized the prompt for the four examples that they always try out.

Do it the other way round. Write down what success means before you write the first word of the prompt. "The classifier should work well" is not a goal. It is a wish. This is a goal: "At least ninety percent of the categories are correct, measured on examples that we have not used for development. Fewer than one percent of the answers have the wrong form. Nineteen out of twenty answers arrive in less than one and a half seconds. A request costs less than half a cent."

Do you hear the difference? With the second version, you can finish. One day all four numbers are reached, and you can stop and go home. With the first version, you are never finished, because one can always do a little better.

You will also have noticed that there is not one goal but four. That is normal. A real application almost always needs several at the same time. Is the content right? Is it consistent, so that the same question in different words gets the same answer? Is the form right? Is it safe, so that no private data appears in it? Is the tone right? Is it fast enough? Is it cheap enough? If you write down only one of these, you will improve this one, and the others will quietly get worse.

## Where do the examples come from?

The heart of every evaluation is the collection of examples. And there is one rule that stands above all the others: it has to look like reality.

Reality is untidy. People write with typing errors. They mix two languages in one sentence. They send an empty message, because they pressed the button too early. They send the entire email history of three years. They ask something that has nothing to do with your product. They ask something about which two reasonable people would disagree. And some of them try to trick you.

If your collection consists only of clean, polite, complete questions, it will show you wonderful numbers, right up to the day of the launch. It is like preparing for a mountain hike on a treadmill.

There are four good sources. The best is real traffic. Take a sample, and remove everything personal from it. The second is people who know the field. Ask them for the difficult cases, for those that they themselves had to think about. The third is error reports. Every mistake that ever reached a customer becomes a permanent example. And the fourth is the model itself. Claude can make a hundred variations out of ten examples. That is useful, but look through them. Generated examples tend to resemble each other more than real ones do. They are too well behaved.

How many do you need? There is no magic number. With a few dozen you get a first impression. If you want to decide between two versions that are close together, you need several hundred. The smaller the difference that you want to see, the more examples you need. And it is better to have many examples that a program can judge than a few that somebody has to assess lovingly by hand.

Pay attention to rare cases. Suppose two percent of your messages are about a safety problem. In a collection of one hundred examples, these are two. If one of them is wrong, is that fifty percent or bad luck? You cannot know. So collect more from this group on purpose, and look at it separately.

## Measuring a review bot

Let us build such a collection for something from our own world. In part one we had a bot that reads pull requests. Somebody has changed its prompt and says that it is better now. How would you know?

You already have the best examples. They are in your version control. Go through the bugs of the last year. For each one there is a change that repaired it, and usually you can find the earlier change that brought it in. That earlier change is your example. A real change, by a real person, with a real bug that got past a real review. The expected result is, "The bot should point at this place, for this reason." Forty of these are a treasure.

But now comes the part that is easily forgotten. You also need changes that were fine. Take forty of those that have been running for a year without trouble. The expected result here is that the bot says little or nothing. Without this second half, you will reward a bot that complains about everything, because somebody who points at every line will also hit the right one.

So there are two numbers. How many of the real bugs does it find? And how many false alarms does it raise for each change? They pull in opposite directions, and the second one decides whether your bot survives. If seven out of ten comments are nonsense, your colleagues will stop reading after a week, and then it does not matter any more how good the other three are.

One warning about this collection. If you give the bot access to the history of the repository, it can look up the repair. Then you are measuring how well it can search. Let it see only what was known on that day.

## The sealed envelope

There is a mistake that even experienced people make, because it does not feel like a mistake.

You have a hundred examples. Eight are wrong. You look at them, understand why, and improve the prompt. Now only three are wrong. You improve again. Now all are right. One hundred percent! You are happy, you release it, and in reality it is eighty four.

What happened? You did not teach the prompt the task. You taught it these hundred examples. It is like a student who has the exam questions from last year and learns the answers by heart. They will get full marks in last year's exam.

So divide your collection in two. With the first part you work every day. You look at the mistakes and improve. The second part goes into an envelope. You open it only rarely, when you believe that you are finished. The number that comes out then is the honest one.

And do not look into the envelope too often. If you open it, see the mistakes, and improve the prompt because of them, then it is no longer a sealed envelope. It has become part of the training material, and you need a new one.

## A coding agent on your own repository

The review bot only had to point at a line. A coding agent changes files, runs commands and says that it is finished. How do you measure that?

Here is how most teams do it the first time. A new model comes out. The team lead takes the bug that the old one could not solve last week and gives it to the new one. It solves it, and everybody in the meeting is impressed. The team switches. A month later the feeling is that nothing has become better, and nobody can say whether the feeling is right. One task, tried once, is the soup tasted from one spoon.

You can build something better in two days, and again the material is in your version control. Choose twenty or thirty tasks from the past of which you know the end. A bug with its repair. A small feature with its tests. For each one, note the commit just before the work began. That is the starting point, and the agent gets the repository in exactly that state, in a fresh container, together with the text of the ticket as it was written then. It does not get the repair, and it does not get the history after that day. You remember why.

Then the judge. It is the second kind, the program, and here that is the best kind there is. The tests that the real repair brought along are your hidden tests. They are the sealed envelope. The agent does not see them and cannot change them. When it says that it is finished, you put them in and run them, together with all the old tests. Green or red. Nobody has to have an opinion.

Three things make the number honest.

Run each task several times, five times for example. You will find tasks that succeed five times, tasks that never succeed, and tasks that succeed twice. There are two ways to count, and they answer different questions. In how many tasks was at least one attempt right? That tells you what the agent is able to do. In how many tasks were all five right? That tells you what you can rely on at night. If the first number is high and the second is low, you have an agent that needs somebody to check every result.

Separate the failures of the agent from the failures of the surroundings. If a run was red because a package could not be downloaded, that says nothing about the agent. Mark it, repeat it, and do not count it.

And look at the price next to the success. Turns, tokens and minutes for each task. An agent that solves the same twenty tasks with half the turns is the better agent, even when the number of green lights is the same.

From now on, when a new model comes out, the meeting is short. Twenty two of thirty before, twenty five of thirty now, at the same price. That is a decision, and not an impression.

## Who is the judge?

You have the examples, you have the answers, and now somebody has to judge. There are five kinds of judges, and the rule is to take the simplest one that can really measure what you care about.

The first judge simply compares. Is it the same or not? This is right when there is a fixed answer. A category. A number. A date. It is fast, it is free, and it never makes a mistake. Just make sure that it ignores small things such as capital letters and extra spaces.

The second judge is a small program. It checks properties. Does the answer have the right form? Are all the fields there? Is it shorter than two hundred words? Does it mention the order number? If the model writes code: does the code pass its tests? This judge is also fast and incorruptible, but it has no taste. It can tell you that a letter has three paragraphs. It cannot tell you that it is rude.

The third judge measures similarity. It compares the answer with a model answer, and says how close they are in meaning. That is cheap, and it is useful for some things. But be careful. Similar is not the same as correct. "The medicine may be taken with alcohol" and "The medicine may not be taken with alcohol" are extremely similar sentences.

The fourth judge is another language model. You give it the question, the answer and a set of rules, and it assesses. It can judge things that no program can judge: the tone, the helpfulness, whether the summary is faithful to the source. We will look at it more closely in a moment.

And the fifth judge is a human being. This is the best one, the slowest one, and the most expensive one. And people do not always agree with each other either. So use people where they are worth the most: for subjects where a lot is at stake, for the final check before a launch, and in order to find out whether the fourth judge can be trusted.

## Can a model judge a model?

At first, this sounds strange. It sounds like letting students mark their own exams. But it works surprisingly well, if you do it properly. There are six rules.

First, give the judge precise criteria. Do not ask, "Is this answer good?" Ask, "Does the answer mention the deadline? Does it explain the next step? Does it contain a claim that is not in the source?" It is the contractor test again. Vague question, vague judgment.

Second, ask for a verdict in a fixed form. Correct or not correct. Or a number from one to five. If the judge writes you an essay, you cannot calculate an average.

Third, let the judge think before it decides. First the reasons, then the verdict. The other way round, it decides first and then looks for reasons, and that is a habit we know from people as well.

Fourth, if possible, take a different model from the one that wrote the answer. Everybody finds their own style convincing.

Fifth, and this is the most important rule: check the judge. Take fifty answers. Let people assess them, and let the judge assess the same ones. Do they agree? If not, look at the cases in which they differ, and improve the criteria. A judge that nobody has checked is only another prompt that nobody has checked. And now it even decides about all your other prompts.

Sixth, know its weaknesses. The best known is that judges of this kind like long answers. A long, elaborate answer looks thorough. If your evaluation says that version B is better, look at whether version B is perhaps just longer.

## After each change, taste everything again

Now you have a collection, a judge and a number. What do you use them for? Mainly for the moment when you change something.

In a system with a language model, everything is a change that can break something. A different word in the prompt. A new model. A small adjustment to the search. A better description of a tool. In normal software you can say, "I only touched this one place." Here you cannot, because everything flows into the same stream of text.

So proceed like this. Record the current state: this prompt, this model, these settings, and these results. This is the baseline. Then change one thing, and only one, because otherwise you do not know in the end what has helped. Then run through everything. Not only the examples that you wanted to repair. Everything.

And then look at the individual groups and not only at the average. This is where the nasty surprises are hidden. Let me tell you about one. A team improves its assistant. The overall result rises from eighty eight to ninety one percent. Applause. The new version goes live. Two weeks later, the complaints pile up, and they all come from customers who want to cancel. The team looks more closely. The common questions had become a little better, and there are a lot of common questions. The cancellations had fallen from ninety percent to eighty. There are only a few of them, and so the average had not noticed. But they were the most important customers of all, because they were the ones who were about to leave.

An average is like the average temperature in a hospital. It says nothing about the individual patient.

If you can, make the evaluation part of your release process. Whoever changes a prompt gets a report with the numbers, and below a certain limit it does not go live.

When you change the model, test both, the old one and the new one, with the same examples. A newer model is better on average over all the tasks in the world. Whether it is better at your task, with your prompt, is something that nobody can know but you.

And since the results vary, let the important examples run several times. If you try something once and it works, you have learned that it is possible. If you try it twenty times and it works nineteen times, you have learned something about your product.

## How it fits into your pipeline

You will want to know where all of this runs. Let us divide it as you would divide any other tests, by speed and by price.

With every change in the code, the ordinary tests run. The finished prompt is put together and compared with its stored version. The code that reads the answers is tested with stored answers, including one that was cut off, one with a refusal, and one in which the first block is not text. No model is called, it costs nothing, and it takes seconds.

If something has changed in the prompt, in the tools or in the settings of the model, a small evaluation runs as well. Thirty to fifty examples, the most important ones. That takes a few minutes and costs a little. The result appears in the pull request, as a small report. Before, twenty eight of thirty. Now twenty nine. These two were repaired, and this one is new. The person who does the review sees not only the changed words but also their effect.

And at night, or before a release, everything runs, several times, in a batch at half the price.

One thing will annoy you at the beginning. The result varies. Yesterday it was twenty nine, today twenty eight, and nobody has changed anything. If you stop the build at every wobble, the team will learn to press the button for "run it again", and then the test is dead. So leave some room, and set the limit below the normal variation. With thirty examples, one more or one fewer means nothing. But keep a few examples outside this rule, those that must never fail. The bot must not reveal data from another customer. There is no percentage for this. One failure, and the build stops.

## Quality has two sisters

An improvement in quality is only half of the news. You always have to ask what it cost.

Suppose a new version is two percentage points better and three times as expensive. Is that good? It depends. For a medical application, perhaps yes. For the sorting of newsletters, certainly not. But in order to decide, you have to know it, and many teams only find out from the bill.

So write down a few more numbers in each evaluation. The tokens, incoming and outgoing. The cost of a request, and above all, the cost of a successful one, which we know from part one. The time until the first word, and the time until the end. The share of errors and retries. And how much comes from the cache.

There is a trap with the time, and that is once again the average. Suppose nineteen answers take one second and one takes twenty. The average is just under two seconds, and that looks acceptable. But one in twenty of your customers has been staring at an empty screen for twenty seconds. That is why we use so called percentiles. P fifty is the time within which half of the answers arrive. P ninety five is the time within which ninety five out of a hundred arrive. The first describes the normal day. The second describes the people who write you an angry email.

And how do you decide in the end? Not for the best quality, and not for the lowest price. Set the bar, which means the quality that you need. Then, from everything that gets over the bar, take the cheapest and fastest. It is very often a smaller model with a better prompt. Or a small one for the easy cases and a large one for the difficult ones. And only the measurement can tell you.

## The number in the meeting

If you lead a team, you will rarely run an evaluation yourself. You will sit in a meeting in which somebody shows a number. "The new prompt is at eighty eight percent, and the old one was at eighty six. We would like to ship it." Everybody looks at you.

You do not need to know the details to ask four good questions, and you have heard all four in this part.

How many examples are behind this? With fifty examples, two percentage points are one example. That is not a difference. It is one bowl of soup.

Did you run it more than once? If the same version gives eighty five on one run and eighty nine on the next, then eighty six and eighty eight are the same number.

Which group became worse? There is nearly always one, and it is not in the average. Ask for it by name. The cancellations, the long conversations, the customers who write in another language.

And what did it cost? Tokens, time, and the price of a finished task.

A team that hears these four questions twice will bring the answers along the third time. That is the whole effect, and it is a large one. You have not learned to evaluate. You have made it normal that a number comes with its size, its variation, its weakest group and its price.

## Being able to see at night

As long as you are developing, you see everything. In production, you see only what you have recorded. And at the moment when something goes wrong, it is too late to start recording.

What do you need to reconstruct later what happened? An identifier that connects all the steps of a task. Which customer it was, as a code and not by name. Which version of the prompt, and which model. How many tokens, how long it took, and why it stopped. Which tools were called, whether they worked, and how long they took. Which documents the search found. Where a check failed. And how the person reacted. Did they click thumbs down? Did they rewrite the draft completely? Did they simply leave?

If I had to choose only one thing from this list, it would be the version of the prompt. Without it you can see that things have been getting worse since Tuesday. With it you can see why.

And what do you not record? You know it from the last part. Not the complete texts. No secrets. No documents from private stores. If you need the content, then take a small sample, cleaned, with limited access, and only for a short time.

With agents, there is one more thing. An agent has many steps, so record each one, in order, as a chain. This is called a trace. If you see only the beginning and the end, you know that the traveler set out in the morning and arrived in the wrong city in the evening. With the trace you see the crossroads.

## The run that became longer

Traces have a second use, and it catches a kind of failure that nothing else catches.

A team has an agent that prepares the monthly report for each customer. It looks up the account, fetches the invoices, compares them with the payments, and writes a summary. It needs about six steps. In the spring the team improves the description of one tool. The sentence becomes longer and more exact. The evaluation is green, because the reports are as good as before. Five weeks later, somebody in finance asks why the bill for the model has risen by forty percent.

They put an old trace next to a new one. The old run had six steps. The new one has eleven. Since the change, the agent no longer begins with the lookup of the account. It begins with a search, gets too many results, searches again, and arrives at the account by a detour. The result is the same. The way there has nearly doubled, and with it the price and the waiting time.

The evaluation could not see this, because it looked at the destination. The traveler still arrives in the right city. They have only started to go by way of three others.

So measure the way as well. Keep a handful of tasks that your agent does well, and for each of them the trace of a good run. After every change to the model, to a tool or to the prompt, let the same tasks run again and put the new traces next to the old ones. You do not have to read them line by line. Three numbers are enough for a first look. How many steps did it take? How many tool calls were refused because of a wrong argument? And was the first tool the same one as before? If one of the three moves, read that trace.

Two runs of an agent are never identical, so do not demand the same path. Demand the same range. Six steps or seven is the weather. Eleven is a change in the climate.

Found on the day of the change, this is five minutes of work. Found on the bill, it is five weeks of money, and a search through everything that was changed in those five weeks.

## The detective

And now it has happened. Something is behaving wrongly. What do you do?

What nearly everybody does is open the prompt and add a sentence. "Make sure that you always state the correct price." They try it once. It works. They are satisfied. Next week it is back.

A good detective does not begin with an arrest. A good detective begins by securing the evidence. So the first step is to capture the failing case exactly. The complete request, as the model saw it. The system prompt, the history, the documents that were found, the tools with their descriptions and results, the settings. Then repeat it, several times. Does it go wrong every time, or one time in ten? These are two completely different cases.

The second step is to find the culprit. There are six suspects. Let us question them one after another.

The first suspect is the context. Was the necessary information there at all? Was it old? Did it contradict something else? There is a wonderful experiment to test this. Write the perfect context by hand. Put exactly the right paragraph into the prompt, and ask again. If the answer is now correct, you have found the culprit. The model is innocent, the prompt is innocent, and it is the search that brought the wrong thing.

The second suspect is the prompt. The information was there, but the model misunderstood the task, or ignored a rule about the form. Take the same context and give it a simpler, clearer instruction. Or add an example. If the behavior changes in the way you would expect, it was the prompt.

The third suspect is the tools. The model has chosen the wrong one, or filled in the form wrongly, or received a confusing answer. Look at what was requested, and what came back. And then call the tool yourself, without any model. You would be surprised how often the tool is simply broken, and the model has been blamed for months.

The fourth suspect is the model. The context is right, the prompt is clear, the tools work, and it still fails. Take exactly the same request and give it to a stronger model. If this one can do it, you have really found a limit of ability. Then you can switch, or raise the effort, or divide the task into smaller parts. But note how much we have ruled out before we came to this conclusion.

The fifth suspect is the settings. The answer stops in the middle. Look at the stop reason, and look at the limit for the output. This is a case for five minutes, and people have spent days on it.

And the sixth suspect is your own code. The part that assembles the history has lost a message. The part that reads the answer stumbles over a special character. Take the captured request and test this code in the ordinary way.

The third step is to change one thing. Then run the whole evaluation and not only the one case, so that you do not repair one thing and break three others.

And the fourth step is the one that everybody forgets when they are relieved. Put the case into the collection. The mistake was expensive. Make sure that you have to pay for it only once.

## The case of the wrong price

Let me tell you one case in full, because it shows how misleading the first impression can be.

An online shop has an assistant. It gives the wrong price for a certain coffee machine. Not always. Perhaps one time in five. The first theory is immediately on the table: the model is hallucinating. The proposed solution is a stronger model. That would double the costs.

One engineer asks for an hour. She takes one of the failing requests from the log and repeats it ten times. It is wrong ten times out of ten. That is odd. In reality it was one time in five, and here it is every time. So it is not chance. There is something in this particular request.

She reads the documents that were found. There are two. In one, the machine costs two hundred and forty nine. In the other it costs one hundred and ninety nine. The second is a page about a sale, from last November. It is still in the index.

She removes the old page by hand and repeats the request. Ten times out of ten, the price is correct. The model is innocent.

But why only one time in five? Because the old page is found only when the customer uses the word offer or discount in the question. That is about one in five.

What was the solution? Not a stronger model. That one would have had the same two prices in front of it, and would have had to guess just as much. Pages about sales now have an end date, and the search leaves out what has expired. In addition, the prompt received one sentence: if two sources state different prices, name the newer one and point out the contradiction. And the evaluation received ten new examples with the word discount.

It took an afternoon. The costs did not double. And the sentence "the model is hallucinating" turned out to be what it so often is: a name for the fact that nobody has looked yet.

## The case that was ordinary code

And a second case, a shorter one, for the sixth suspect, because developers like to overlook this one. It is unpleasant to suspect oneself.

A team has an assistant for technical questions. With short conversations it is excellent. With long ones, it begins to say strange things after a while. It asks for something that the user has already answered. It repeats a suggestion that has just failed. The team is sure that it knows this. The context is getting too long, and the model is losing the thread. There is talk of a larger model, and of summaries.

One of them prints the complete request from the twelfth turn. He does not read the prompt. He only counts the messages. There should be twenty three. There are twenty.

The code that loads the history from the database fetches the last twenty entries. Somebody had written this as a precaution at the very beginning, when nobody could imagine a longer conversation. So the first messages were missing, and these were the ones in which the user had described the problem. The model had not forgotten anything. It had never been told.

The number twenty was in a function that had not been touched for a year. No evaluation had noticed it, because all the examples in it were short. The repair took a minute. After that they wrote an ordinary test, without any model, that stores forty messages, loads them again and counts them. And they added five long conversations to their collection.

If a behavior changes suddenly at a round number, at twenty messages, at four thousand characters, at one hundred entries, then do not think of the model first. Models do not like round numbers. Programmers do.

## The test with real people

Your evaluation says that the new version is better. Is it really? You know that it is better on your examples, with your judge. Whether it is better for real people is something that only real people can tell you.

For this there is the A B test. One part of the users gets the old version, the other gets the new one, and you compare what happens. A few rules make the difference between a real test and an expensive coincidence.

Divide by users, and not by individual requests. Otherwise one person talks to two different assistants in the same conversation, and that is confusing for them and useless for you. And whoever has been given a version keeps it.

Decide beforehand which number counts. Beforehand. If you collect twenty numbers and look afterwards for the one that has improved, you will always find one. Perhaps it is the share of tasks that were finished. Perhaps how often somebody asks for a human. Perhaps how much people still change in the draft. In addition, choose a few numbers that must not get worse: errors, refusals, time, cost. They are the guard rails.

Begin small, with a few percent, and increase it step by step while you watch the guard rails.

Mark each request with its version. Otherwise you will have a lot of data at the end and no result.

Be patient. On Monday people behave differently from Saturday. So the test should run for at least whole weeks, and with enough people. The greatest temptation is to stop on the second day because it looks so good. If you throw a coin and it shows heads four times in a row, you have not discovered a magic coin.

Never skip the evaluation beforehand. The real world is there to confirm that something is better. It is not there to find out that the new version reveals private data. Your customers are not your test set.

And prepare the way back. The version of the prompt should be a setting that you can change in a minute, without a new release. You will be braver when you know that you can turn round.

## The circle closes

If you think about the eight parts of this book, you will notice that they all form one circle. You choose a model, and you need an evaluation to know whether it was the right one. You build an agent, and you need traces to see where it goes. You write a prompt, and only the examples show whether it is better than the old one. You ask for a change in your code, and a failing test shows whether you were understood. You design tools, and the errors tell you which description is unclear. You set up Claude Code, and the test you give it is its compass. You protect the system, and your collection of attacks tells you whether the protection holds.

Teams that measure learn from each mistake. Teams that do not measure have the same discussion every month, and the loudest voice wins it. The difference between them is not talent, and it is not the model. It is a file with a few hundred examples, and the discipline to run it after each change.

If you are going to do only one thing tomorrow because of this book, let it be this. Take twenty real cases from your application. Write next to each one what a good answer would be. That is a beginning, and it takes one morning. Everything else grows out of it.

## What to remember from part eight

Language models cannot be tested by exact comparison. Use an evaluation: many examples, a way to judge them, and a rate that you compare between versions. Keep the classic tests for the ordinary code.

Define success before you write the prompt, with numbers, and in several dimensions: content, consistency, form, safety, tone, speed and cost.

The examples have to look like reality, including the ugly part of it. The best sources are real traffic, experts and past mistakes. Collect enough examples from rare but important groups.

For anything that raises alarms, such as a review bot, include harmless examples too, and count the false alarms.

Keep one part of the examples in a sealed envelope. Do not tune on it.

Choose the simplest judge that measures the right thing: comparison, code, similarity, model, human. Similar does not mean correct.

A model as a judge needs precise criteria, a fixed verdict, reasoning before the verdict, preferably a different model, and a comparison with human judgments. It tends to favor long answers.

Record a baseline, change one thing, run everything, and look at the groups and not only at the average.

Measure cost and time too. Use percentiles, because the average hides the slow cases. Of everything that is good enough, take the cheapest and fastest.

Log identifiers, versions, tokens, duration, stop reasons, tools and found documents. Do not log private contents or secrets. For agents, record a trace.

When debugging, capture the exact request, repeat it, and question the six suspects: context, prompt, tools, model, settings, and your own code. Insert the perfect context by hand in order to test the search.

In an A B test, divide by users, choose the main number beforehand, start small, run whole weeks, and keep the way back open.

Measure a coding agent on past tasks from your own repository, from the commit before the work, with the real repair's tests as hidden judges. Run each task several times, and count both the tasks that succeeded at least once and those that succeeded every time. Do not count failures of the surroundings.

A number in a meeting comes with four others: how many examples, how much it varies between runs, which group became worse, and what it cost.

For agents, compare the way and not only the result: the number of steps, the refused tool calls, and the first tool.

And every mistake becomes an example, so that it costs you only once.

## Before you take off your headphones

That is the end of this book. You have walked a long way, perhaps literally.

If you are preparing for the exam, go back once more to the eight sections called What to remember. Listen to them on different days and not all at once. When a sentence comes and you already know how it ends, that part is done. When a sentence surprises you, go back to its chapter. Then take the printed volume and do the practice questions there, because recognizing something when you hear it is easier than deciding between four answers that all sound reasonable.

And if you are not preparing for anything, and were simply curious, that is the best reason of all. Models, prices and names will be different a year from now. The questions will be the same. Did you measure it? Who decides what happens next? What is on the page? What does the tool really receive? What enforces this? And how would you know if it got worse?

Thank you for listening. Enjoy the rest of your walk.
