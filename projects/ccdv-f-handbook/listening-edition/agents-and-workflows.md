# Part Two. Agents and Workflows

Imagine that you are going to visit a city you do not know, and you have two ways to do it.

The first way is a printed itinerary. At nine o'clock the cathedral, at eleven the museum, at one o'clock lunch in a particular restaurant. You know in advance how long it takes and roughly what it costs. If something goes wrong, you look at the paper and you can point to the line where it went wrong.

The second way is to hire a local guide and say, "Show me something I would never have found myself." Now the day depends on what happens. The guide sees that a market is open and changes direction. You may come home with the best story of your life. You may also come home at midnight, having paid for six taxis.

Neither way is better. But it would be strange to hire the guide when all you wanted was to walk from the station to the hotel. And it would be just as strange to print an itinerary for a day whose whole point is that you do not know what you will find.

This is the difference between a workflow and an agent, and this part of the book is about telling them apart, building both, and keeping the second kind from running up the taxi bill.

## Who decides what happens next?

The word agent has been stretched until it covers almost anything. A prompt followed by another prompt is called an agent. A system that works on its own for six hours in a production code base is also called an agent. If two things are so different, using one word for both causes real damage, because they fail in different ways, cost different amounts, and have to be tested differently.

Anthropic uses a clean distinction, and it is worth learning exactly. A workflow is a system where the models and the tools are connected through paths that were written in code beforehand. An agent is a system where the model directs its own process. It decides which tool to use, in which order, how many times, and when the work is done.

Notice what the distinction is not about. It is not about how clever the system is. A workflow can use three models, a search engine, a validation step and a retry path, and be far more sophisticated than a simple agent that calls one tool in a circle. The only question is who decides what happens next. Your code, or the model?

That single difference spreads into everything else. In a workflow, the control flow is something you can read. In an agent, it appears only while the thing is running. The cost of a workflow has a natural limit, because there are only so many steps. The cost of an agent has no limit unless you set one. You know approximately how long a workflow takes. An agent may take ten seconds or ten minutes for requests that look the same. You can test every step of a workflow separately. An agent has to be tested as a whole, from beginning to end. And when something breaks, with a workflow you read the code, and with an agent you read the transcript, which is the long record of everything the model said and did.

## When do you really need an agent?

There is a precise signal, and once you know it you will use it all the time. You need an agent when the number and the kind of the steps depend on what the earlier steps discover.

Think of a mechanic who hears that a car makes a strange noise. Nobody can write down the steps in advance. First they listen. Depending on what they hear, they look at the wheels or under the hood. Depending on what they see there, they take something apart, or they do not. The second step cannot be known before the first step is finished. "Find the bug that makes these tests fail and fix it" is a task of this kind. Which files must be read depends on the error. Which change is needed depends on what is in the files.

Now compare: "Summarize this document, translate the summary, and check the translation against our glossary." Three steps. You knew all three before you had even seen the document. That is a workflow, and giving it to an agent would be like asking the mechanic to use their creativity in filling up the tank.

What does it cost you when you choose an agent without needing one? You get results that differ from run to run. You get a bill without a ceiling. You get debugging that feels like archaeology, digging through layers of transcript. And in return you get flexibility that you do not use.

So the documented advice is to begin with the simplest thing that could work, and to add complexity only when it can be shown to improve the results. Very often the simplest thing is one good call, with the right information in it and a few examples. Going from one call to a workflow should be forced on you by a task that really has stages. Going from a workflow to an agent should be forced on you by a task whose stages you cannot list.

A typical proposal in a meeting sounds like this. "We receive support emails. Let us build an agent. It gets a classification tool and six extraction tools, one for each category, and it decides which to use." It sounds modern. But listen to the task. Classify, then extract with the prompt for that category. It is always two steps, always in the same order. The strongest objection is not the price or the speed. It is that there is no decision here for the model to make. All you would add is the possibility that it decides wrongly.

## Three jobs from a developer's week

Let us practice this with three jobs that you know.

The first one. Before each release, somebody has to write the release notes. Collect the merged changes since the last version, sort them into new features, repairs and internal work, write one sentence for each, and put everything into the usual form. You can write down all the steps now, before you have seen a single change. That is a workflow. Two or three calls and some ordinary code. If you make an agent out of it, you will one day have release notes that mention a change from the year before, because the agent found it interesting.

The second one. A test in the pipeline fails about once in thirty runs. Nobody knows why. What is the second step? You cannot say. It depends on whether it always fails at the same line, whether it fails only when it runs together with others, and whether the clock is involved. That is an agent. Give it the logs of ten failed runs, permission to run the test as often as it likes, and a limit.

The third one is in the middle. You want to update a library, and the new version has changed the names of four functions. Which files are affected? A search will tell you, so you have a list. For each file, make the change, and run the tests. That is a workflow with a loop around it, even though there are two hundred files. But if the new version changes the behavior and not only the names, each file is a small investigation of its own. Then let the outer part be ordinary code that goes through the list, and let a small agent work on each file, with a clean desk and its own limit.

This mixture is very often the right answer. The code holds the list, and the model does the thinking for each entry on it. An agent that has to remember a list of two hundred files will forget some of them. A loop in your program will not.

## The loop under everything

Whatever name an agent framework has, underneath there is one small loop. If you understand it well, no framework can confuse you, because when the framework misbehaves, this is the level where you find out why.

Let us tell it as a conversation between your program and Claude.

Your program sends a message, and together with it a list of tools. Here is what the customer wants, and here are the things you may ask me to do. You may ask me to search the orders. You may ask me to issue a refund.

Claude reads this and answers. It cannot touch your database. It has no hands. What it can do is write a structured request. "Please call the order search, with this email address." The response has a field called the stop reason, which says why Claude stopped writing, and in this case it says tool use. That is Claude's way of saying: I am waiting for you.

Now your program does the work. It runs the search in your own code, with your own permissions. Then it writes the result down and sends everything back: the original question, Claude's request, and the result.

Claude reads it all again and decides. Maybe it asks for another tool. Maybe it has enough and writes the answer for the customer. In that case the stop reason says end turn, and the loop is over.

That is it. Send, look at the stop reason, run the tools, append, send again. In code it is about forty lines. Everything else in this part is about the difference between those forty lines as a demonstration and those forty lines as something you would leave running overnight.

## Five details that separate a demo from a product

The first detail is order. Before your program sends back the results, it has to put Claude's own message into the history, with the tool requests in it. A result without the request it answers makes no sense, and the service will refuse it.

The second detail is that Claude may ask for several tools at the same time. It may say, please look up order one, order two and order three. Every request has its own identifier, and every single one needs an answer. If you write code that handles the first request and ignores the rest, it will work beautifully in the demonstration, where only one tool is ever called, and it will break in the second week. There is a setting that limits Claude to one tool at a time. It makes the loop simpler, but it costs you more round trips.

The third detail is about truncation, and it is the one that can really hurt. Every response has a maximum length. If Claude reaches that length in the middle of writing a tool request, the request is cut off, and the stop reason says max tokens. Now imagine that the request was to delete a file, and the path was going to be a long one, but it was cut after the name of the folder. The fragment may still look like a valid path. If your program runs it, you have deleted the wrong thing. So the rule is absolute. If the response was cut off, do not execute the tools in it. End the run, or try again with more room.

The fourth detail is what to do when a tool fails. Your instinct as a programmer is to raise an exception and stop. Here that instinct is wrong. Send the error back to Claude as the result, marked as an error. "No customer found with this address. The address must contain an at sign." Claude reads it, sees what it did wrong, and tries something else. This ability to recover is the whole reason for having a loop. If you throw an exception, you throw away the run at the very moment when it was about to be useful.

The fifth detail is to count. Every response tells you how many tokens were used. Add them up as you go. You cannot enforce a budget that you do not measure.

One small addition. Some tools run at Anthropic and not in your program. Web search is one example, code execution is another. You write no code for them, and the results appear directly in the response. Sometimes such a turn takes long, and the service pauses it. The stop reason then says pause turn, and the right reaction is simply to send the conversation back, so that it can continue.

## Three budgets, not one

An agent without an exit is a taxi with the meter running and nobody inside. You need limits, and you need three of them, because each catches a failure that the other two cannot see.

The first limit is on the number of turns. One turn is one trip to the model and back. This catches the agent that goes back and forth between two tools forever. How high should it be? Do not guess. Look at the successful runs. If ninety nine out of a hundred finish within fourteen turns, then a limit of twenty five is generous and still a limit.

The second is on tokens, which means on money. Think of an agent that opens an enormous file in its second turn, three hundred thousand tokens, and then carries it through the next fifteen turns. Only seventeen turns. The first limit sees nothing wrong. But each of those turns read the whole file again.

The third is on time. Some runs make few turns and use few tokens, and still never finish, because a tool is hanging. The agent called a service, and the service does not answer. If there is a user waiting, or a queue that will give the job to somebody else after two minutes, only a clock can save you.

Turns, tokens, time. If you remember the three words, you have remembered the design.

What should happen when a limit is reached? Two things. First, give back what you have. Do not throw an exception that destroys everything. The history up to this moment is valuable, both for understanding what happened and for continuing later. Second, record which limit it was. Let me show you why. Suppose your log says, "The agent failed." Nobody can do anything with that. Now suppose it says, "Twelve percent of the refund requests hit the turn limit, and all of them started with a search for a badly formed email address." That is not a mystery any more. That is a task for this afternoon.

There is also a small subtlety about money. You learn what a response cost only after it has arrived. So the response that breaks the limit has already been produced, and it will be billed. If you set a limit of two dollars, you may end up at two dollars and thirty cents, and more than that if several things were running in parallel. A limit is a fence, not a wall. Put it a few steps before the cliff.

## Five patterns that solve most problems

Most systems that are called agents would be better as workflows, and most workflows are built from five patterns. They come from Anthropic's own guidance and you should know them by name.

The first is prompt chaining. One call produces something, the next call builds on it. Write an outline, check the outline, then write the document. What makes it valuable is the check in the middle. It is the same reason why a builder inspects the foundation before putting up the walls. A bad outline that is caught costs almost nothing. A bad outline that is not caught costs a whole document.

The second is routing. We met it in the first part. Look at the request, decide what kind it is, and send it to the handler for that kind. There are two reasons to do this. Different kinds may need different prompts and tools, and easy requests can go to cheaper models. The danger is silent. If the classifier is a little off, hard requests go down the cheap path, and nobody complains, because an answer does come back. So measure the quality separately for each category. An average hides this kind of problem perfectly.

The third is parallelization, and it has two forms that look alike and serve opposite purposes. In the first form, called sectioning, you cut a task into independent pieces and run them at the same time. You do this for speed. The total time becomes the time of the slowest piece. A classic use is to answer the user's question on one side, while on the other side a second call checks the question for violations of your policy. In the second form, called voting, you give the same task to several calls and compare what they say. You do this for confidence, not for speed. If you ask three times for security problems in a piece of code, you find more than if you ask once, and when all three name the same problem, you can take it seriously.

The fourth is called orchestrator and workers. One model looks at the task, cuts it into pieces, hands the pieces to others, and puts the results together. How is this different from sectioning? In sectioning you know the pieces in advance. Here the model finds them. You would use it for a change that has to be made in many files when you do not yet know which files. This is the place where the border between workflow and agent becomes blurred. The overall shape is fixed by you. The pieces are chosen by the model. If you can list the pieces yourself, use sectioning. It is cheaper and more predictable.

The fifth is evaluator and optimizer. One call writes, another call criticizes, the first improves, and so on, like an author and an editor. It works when you can say clearly what good means, and when another round really makes the result better. Translating literature is a good example. It needs a firm limit on the number of rounds, because two models can be polite to each other forever. And if a program can do the judging, let the program do it. If the question is whether the tests pass, run the tests. Do not ask a model for its opinion about whether they would pass.

Let me repeat them in one breath. Chaining, for steps you know. Routing, for kinds of request. Parallelization, by sections for speed, or by votes for confidence. Orchestrator and workers, for pieces you cannot predict. Evaluator and optimizer, for quality that grows with each round.

## Sending somebody else to the archive

Now we come to subagents. A subagent is a separate agent that is started for one limited task. It has its own conversation. It does its work, and at the end only its final message comes back to the one that started it.

Why is that so useful? Because of what does not come back. Picture yourself writing a report, and you need one fact that is buried somewhere in the archive. You could go down yourself, open forty boxes, and carry all of them back to your desk. Your desk would be covered for the rest of the week. Or you send a colleague. They open the forty boxes, and they come back with a note: "It is in the contract from March, page six." Your desk stays clean.

That desk is the context window. Suppose the agent needs to know where the login is handled in a large code base. Finding out means reading forty files, perhaps two hundred thousand tokens. If the main agent does it, those two hundred thousand tokens stay in its conversation, and they are sent and billed again on every turn that follows. If a subagent does it, the main conversation grows by two paragraphs.

This is called context isolation, and it is the main reason to use subagents. There are three smaller ones. Several subagents can work at the same time. Each can have special instructions, so that the expert for database changes carries knowledge that would only disturb the others. And each can have a limited set of tools. A subagent that reviews documentation and has only been given tools for reading cannot change anything. It is not that you asked it nicely. It simply has no way to do it. Keep that thought, because it returns in the part about security. A limit that is built in is worth more than a limit that is written down.

## The colleague who knows nothing

There is a price, and engineers underestimate it every time. The subagent knows nothing about your conversation. Nothing. It has not seen what you discussed, it does not have the results you collected, it does not know what you decided three turns ago. The only thing that crosses the border is the text you give it when you start it.

So if you say, "Fix the problem we found," the colleague stands in the doorway and has no idea what you are talking about. It will start to investigate from the beginning. It will spend time and money to discover what you already knew, and it may discover something else. A subagent with a vague task is worse than no subagent.

A good task names the file. It quotes the error message. It says what has already been tried and what has been decided. It says what form the answer should have. If writing all of this down takes longer than doing the work, that is your answer. Do the work yourself.

So the rule is this. Use a subagent when the task involves a lot of reading and a short answer. Do not use one when the task makes sense only to somebody who has followed the whole conversation.

There is one more risk. Subagents can start subagents. One request can become a tree, and trees grow. So limit how deep it goes, how many run at once, and how much the whole thing may spend. The Agent SDK, which we will come to in a moment, has settings for all three. By default the depth is three layers and up to twenty can run at the same time. The spending limit counts the money of the whole tree. Some models delegate more readily than others, so what was harmless with one model may surprise you with the next. Do not rely on a sentence in the prompt that says "please do not start too many". Set the number.

## What the colleague should have been told

Here is the same thing in a developer's life. You have been looking at a problem with your main agent for an hour. Payments are sometimes recorded twice. You have found out that the payment provider repeats its message when your server does not answer within ten seconds. Now you want to send a subagent to look at the code that receives these messages.

The bad task is, "Check the payment code for duplicates." The subagent finds a function that removes duplicate entries from a list of cards. It looks at it thoroughly and reports that it is correct.

The good task goes like this. "The payment provider sends the same message again if we do not answer within ten seconds. Both messages carry the same event number. Find the code that receives these messages, and tell me whether it checks the event number before it records the payment, and whether two simultaneous messages could both pass this check. We have already excluded the front end. Do not change anything. Answer in at most ten lines, with the file, the function, and the reason."

The first task has six words, and it costs you a wrong answer that sounds convincing. The second takes two minutes to write. Everything in it is something that you know and the subagent does not. If you want to test your task before you send it, imagine that you find it in your inbox on the first morning after three weeks of holiday. Could you begin?

## When more agents make the work slower

Subagents are so pleasant to use that the next idea comes by itself. If one helper is good, six must be better. A planner, a researcher, an architect, a coder, a tester and a reviewer. On a whiteboard it looks like a well run company.

A team builds exactly this for a small change. A new field, the delivery note, must be added to the order service. The planner writes a plan. The researcher reads the code and writes a summary. The architect reads the summary, not the code, and decides where the field goes. The coder reads the decision and writes it. Forty minutes and a lot of money later, the tests fail. The researcher had noticed that orders are also written by a nightly import, which has its own copy of the list of fields. That sentence was in its notes. It was not in the summary. Nobody after the researcher ever heard about the import.

Think of the game where children whisper a sentence along a row. Every handover is a summary, and a summary drops something, and nobody can know in advance whether the dropped thing was the important one. That is the price of each handover. You also pay in money, because every agent reads the same files again and carries its own instructions, and you pay in time, because they wait for each other.

One engineer then gave the same task to a single agent, with the code open and the tests to run. It was finished in eight minutes. It found the import, because it read the code itself and did not read a report about the code.

So when is a second agent worth it? There are two honest cases. The pieces are really independent, as when twenty modules are reviewed and none of the reviews needs to know about the others. Or the helper protects the main conversation from a mountain of reading, as in the archive. When every step depends closely on the one before, and the whole thing makes sense only to somebody who holds all of it in their head, keep it in one session.

If you lead a team, ask one question when somebody shows you a diagram with six boxes. What did one agent with good tools score on the same twenty tasks? If nobody has measured that, the diagram is a guess. Add the second agent on the day when you can show that the split is better in accuracy, in cost or in speed.

## The desk that fills up

An agent that works for a long time has a problem that every one of us knows from our own desk. Things arrive, and nothing leaves.

The instructions are there from the beginning. The descriptions of the tools are there. Then every request to a tool, every result, every message. The results are the worst. One careless command that prints a long log can add thousands of tokens in one turn, and all of them will be sent again on every later turn. So the agent gets slower and more expensive with every step, and also a little less focused, because the important sentence from the beginning is now one sentence among thousands.

There are three tools against this, and they work together. They are called compaction, context editing, and the memory tool.

Compaction means that Claude writes a summary, and the summary takes the place of the old conversation. Think of the notes that a doctor leaves for the night shift. Not everything that was said, but the condition of the patient, what has been found, what has been decided, and what must happen next. By default this happens when the conversation reaches one hundred and fifty thousand tokens, and you can set the limit lower, but not below fifty thousand. There is also a newer form, called compaction on demand. Here your program chooses the moment. That is better, because your program knows when a piece of work has just been finished. It can also keep the most recent turns word for word, and it can prepare the summary in the background while the work goes on. Where it is available, the documentation recommends it.

Compaction has one weakness, and it cannot be removed, because it is what a summary is. Something gets lost. A detail from the first hour, which nobody considered important, may be missing in the fourth hour. The same is true for instructions. If you wrote an important rule only in your very first message, it may not survive the summary. So put lasting rules in a place that is sent again with every request, such as the system prompt or, in Claude Code, the project's instruction file. The night shift gets the notes, but the rules of the hospital hang on the wall.

## Throwing out the old printouts

The second tool is context editing. It does not summarize. It removes. The most common form takes away the oldest results of tools and leaves a short note in their place, saying that something was here and has been cleared.

This fits a very common situation. The agent searched for something forty times. The last three results matter. The thirty seven before them were read, used, and are now waste paper. By default the clearing starts at one hundred thousand tokens, and the three most recent tool uses are kept.

Two settings deserve a comment. You can say how much must be freed at least, each time. Why would you care? Because of the cache. When you clear something from the conversation, everything after that point has to be stored in the cache again, and that costs money. If you clear a tiny piece on every turn, you destroy your cache on every turn. So clear rarely, and clear a lot. The other setting protects certain tools. If one of the results was the company policy that the agent must follow until the end, you can say that this one is never to be cleared.

And here is a nice property. The removal happens on Anthropic's side, just before the model reads the prompt. Your own copy of the conversation stays complete. You do not have to keep two versions in agreement.

The third tool is memory. Claude gets a place where it can write files and read them later. When the clearing comes close, most models receive a warning, and they can write down what they do not want to lose. It is like a note in your pocket before you go under anesthetic. There is one exception to remember. Opus 5.6 does not get this warning. So with Opus 5.6, tell it in the instructions to write down important findings while it works, and not at the last moment.

If you set up none of these tools, what happens when the window is full? The service refuses the request, says that the prompt is too long, and your loop has no elegant way out. So decide before the run, and choose limits that leave some space.

## Do not rewrite history

There is a tempting alternative to all this. You have the conversation in your own program. It is only a list. Why not go through it, shorten the old messages, delete what is no longer needed, and send the shorter version?

On recent models you must not do that, and the reason is interesting. The model's thinking is stored in the conversation as separate blocks. Each block belongs to the exact conversation in which it was produced. When you send the conversation back, the service checks whether everything that came before the block is still the way it was: the system prompt, the tools, the messages. If you have changed something, the check fails. On Opus 5.6, Sonnet 5.6 and Fable 5.2, a failed check means that the request is refused.

It is a bit like the logbook of a ship. You may add a new line at the bottom every day. You may not go back to last Tuesday and make it sound better.

So the rule for current models has a short name: append only. Add at the end. Send the answers back exactly as you received them. And leave the cleaning up to the tools that were made for it. If you take over an older agent that trims its own history, this is the first thing that will break when you upgrade the model. It is also exactly the kind of change that looks harmless in a code review.

## Where does the work live?

When people say that an agent needs memory, they mean three different things, and mixing them up leads to bad designs. Let us separate them.

The first is the state of the conversation. That is the history of messages. It is what makes the agent coherent from one turn to the next. It is also exactly the thing that gets summarized.

The second is the state of the task. That is the work itself. The files that have been written. The rows that have been updated. The plan, with the finished steps crossed out. This should live outside the conversation, always. Let me tell you why, with a small story. An agent is moving two hundred customer records from one system to another. After one hundred and twenty records, the conversation is compacted. The summary says, quite correctly, that the migration is in progress and more than half is done. More than half. Which half? The agent does not know, so it starts from a point that seems reasonable, and eleven customers now exist twice. If it had written the number of every finished record into a small file, nothing would have happened. It would have opened the file and continued with number one hundred and twenty one.

Writing progress to a file is the most effective protection against losing information in a long run. It costs almost nothing. And it has a pleasant side effect: you can open the file yourself, while the agent is working, and see how far it is.

The third kind is memory between sessions, things that should still be known next week. The memory tool gives you this on the API. The Agent SDK can also resume an old session with everything that was in it, or make a copy of it, so that you can try a different approach without damaging the original.

If you want one sentence to take with you, take this one. The conversation is the working memory of the model, not your database. If losing the transcript would mean losing work, the design is wrong.

## Three hundred and forty test files

The same idea helps with a job that nearly every team has on its list. Your tests are written for an old test library, and you want to move them to a new one. Three hundred and forty files.

If you say to an agent, "Move all the tests to the new library," it begins with great energy. After fifty files the conversation is full, and it is summarized. After ninety it has slightly changed its own style. At one hundred and thirty it says that the migration is finished, because in its summary it looks finished.

So let it begin by writing a list of all the files into a file, each with the word open next to it. Then let it take the next open one, change it, run this one test, commit, and write done next to it. If it does not succeed after two attempts, it writes the word difficult and a reason, and goes on. Now it does not matter when the conversation is summarized. It does not even matter if your computer restarts. Whoever opens the list knows where to continue, and that can be an agent, or a colleague, or three agents that each take a third of it.

And before all three hundred and forty, do three by hand, together with the agent. Discuss the style. These three become the example for the rest. A mistake in the first file costs you a minute. The same mistake in three hundred files costs you a week.

## Two agents in the same folder

I said that three agents could each take a third of the list. That is true, but only if they do not stand in the same room.

A developer tries it on a Friday afternoon. Three terminals, three agents, one folder on the laptop. The first works on a bug in the login. The second writes tests for billing. The third updates a library. After five minutes, the first one reports that tests in billing are failing, which it never touched. Of course they fail. The second agent is in the middle of writing them. The third has installed its library and rewritten the lock file, and now the first is testing against packages that it did not choose. Then one of them switches to another branch, and the other two are suddenly standing in different code. Each of them sees changes that it did not make, and each of them, being helpful, begins to repair them.

Think of three mechanics. They can work on three cars in three bays. They cannot work with six hands under one hood.

Git has had the tool for this for a long time, and it is called a worktree. It is a second folder that belongs to the same repository and has its own branch and its own files. Give every parallel agent its own worktree, or its own container in the cloud. Coding tools such as Claude Code can create one for you. Each agent then has its own files, its own installed packages and its own test run. When it is finished, its work arrives as one small branch that you can read and merge.

Two things stay shared even then, so think about them before you start. The first is everything outside the folder. Three agents that run their tests against the same local database, or want the same port, will still disturb each other. The second is the files that everybody needs to change. Two agents must not both add the next numbered database migration, and they must not both edit the one file that describes the interface between the services. Decide who owns such a file before the work begins, or let one agent do that part first and start the others afterwards.

## When the job restarts halfway through

The list with the words open and done has one weak moment, and a senior engineer will have seen it already. It is the moment between doing a thing and writing down that it was done.

A long job never fails politely at the end. The network drops at file seventy. The laptop goes to sleep. A rate limit stops the worker. Now picture an agent that sends each customer with an unpaid invoice a reminder. It sends the email to customer number four hundred and twelve, and at that moment the process dies, before the word done is written. In the morning somebody restarts the job. It opens the list, finds number four hundred and twelve still open, and sends the email again. With a reminder, that is embarrassing. With a refund, it is money.

There is a word for the property you want. An operation is called idempotent when doing it twice leaves the world exactly as doing it once. Setting a customer's status to closed is idempotent. Do it five times, the status is closed. Adding ten euros to a balance is not.

You do not get this property by asking for it in the prompt. You build it into the tools. Three habits cover most of it. First, look before you create. Before the tool opens a pull request for task number ninety one, it checks whether a pull request for task ninety one already exists. Second, send a key. Most payment and email services accept a key with the request, and they promise to carry out a request with a certain key only once, however often it arrives. Build the key from the task itself, for example from the invoice number and the word reminder, so that a restarted job produces the same key again. A random key that is made fresh on each attempt protects nothing. Third, write done only after the other side has confirmed, and never before.

With these three, a restart is boring. The job repeats the one step it was not sure about, the service answers that it has seen this key already, and the list moves on. That is how every step of a long agent should feel: safe to play again after a power cut. And it is true for every framework from every provider, because it is not about the model at all.

## Where should a human stand?

An agent that asks permission for everything is useless, and an agent that asks permission for nothing is dangerous. So how much should a human approve?

The usual discussion goes in circles, because people talk about trust. There is a better question. Which actions are expensive to undo? Reading a file can be undone by forgetting about it. Writing a draft can be undone by deleting the draft. But a sent email is sent. Refunded money is gone. A deleted record may be in a backup, or it may not. Put the human in front of the actions that cannot be taken back, and let the rest flow.

There are three good places for a checkpoint. The most valuable one, by a wide distance, is right before an action that cannot be undone. In your program this is a gate. When the agent asks for a harmless tool, it runs. When it asks for a refund, the run stops, a person gets a message, and the run waits until there is an answer.

The second good place is after the plan. Let the agent look around and say what it intends to do. A person reads the plan, corrects it, and agrees. Then the agent works. One thoughtful decision replaces thirty small ones, and it comes at the moment when changing direction is still cheap.

The third is on a signal. The agent is not sure, or it has reached a limit, or it has met an error that it cannot solve. In that case it should hand over to a person and not try for the ninth time.

What if the person says no? Then the agent should hear about it in the same way as it hears about everything else, as the result of the tool. "Denied by the reviewer. Do not try this action again." Claude will look for another way, or explain that it cannot continue. A denial is information, not a crash.

And now the trap. Imagine a system that asks before reading each file. On the first day, the person reads every question. On the third day, they read half of them. In the second week, the finger is on the button before the text has appeared. This is called approval fatigue. It is worse than having no checkpoint at all, because on paper there is human oversight, and everybody relies on it, and it does not exist. If you want people to pay attention, ask them rarely, and ask them about things that matter.

## The agent that walks in circles

Let us go through the four failures that appear in every agent system if it runs long enough. For each of them there is a fix in the structure, and for each of them people first try a fix in the prompt, and the prompt is the weaker one.

The first failure is the loop that does not end. The agent searches for something. The result does not help. It searches again with one word changed. And again. Or it reads the same file every few turns, because it no longer knows that it has read it.

The fix has three layers. A limit on turns contains the damage in any case. A small check in your program notices when the same tool is called with the same arguments three times, and then it can send a message: you have already tried this, and it gave the same result. And the file with the progress, which we talked about, removes the cause. An agent that writes down what it has done does not need to do it again.

## The agent that costs ten times too much

The second failure is harder to see, because everything appears to work. The agent finishes. The answer is right. But each run costs ten times what you calculated.

Where does the money go? Big tool results that stay in the conversation. A high effort level on turns that need no thinking. A tree of subagents that became wider than anybody expected. And very often, a cache that never works.

That last one deserves a story. A team notices that its agent is expensive, although caching was switched on weeks ago. They look at the usage report, and the number of tokens read from the cache is zero. Every time. The code for caching is correct. Then somebody prints two prompts and puts them next to each other. The very first line of the system prompt says, "The current time is," and then the time, with seconds. A helpful idea from somebody, months ago. But the cache works only if the beginning is identical, and the beginning was different in every single request. One line, at the wrong end of the prompt, had canceled the whole saving. They moved the time to the end, and the bill fell by most of its amount overnight.

So log the full usage of every turn, including the cached tokens and the thinking tokens. Set a limit on cost. And cut large tool results where they enter. A tool that can return a file of four hundred thousand tokens should not do so. It should return the first part and a note that says how to get more.

## The agent that keeps knocking

The third failure is a tool that fails again and again. The database is down. A password has expired. Claude receives the error, thinks about it, and tries again with some creative variation. It is like a person knocking on a door, then knocking with the other hand, then knocking in a friendly rhythm. Nobody is at home.

Here is the thought that helps. If a tool has failed three times in a row, the problem is not the way the agent asks. The problem is the environment, and no further attempt will change it. So count the failures that come one after another, and end the run when there are too many. A counter for each tool is the more careful version, because then two different tools that each fail once do not end the run.

Also separate the errors that can pass from the errors that cannot. A timeout may be gone in a minute. "Too many requests" may be gone in a minute. "You are not authorized" will not be gone in a minute. It will be exactly the same after five attempts. When you see that one, stop.

## The agent that makes things up

The fourth failure is invented arguments. The agent asks for an order with a number that does not exist. It sends a word where a number belongs. It gives a status that your system has never heard of.

Most teams say, "The model hallucinates, we need a better model." In most cases it is not the model. It is the description of the tool. Suppose a tool has a field that is described only as "the status". What would you write there, if you were new? You would guess. Maybe "in progress". Maybe "pending". You would invent something reasonable, and that is what the model does. Now suppose the description says that there are exactly three values, open, shipped and canceled. There is nothing left to invent.

So there are four measures, in order of importance. First, check every argument in your own code before you run anything, and never assume that it is correct because you declared how it should look. When the check fails, say exactly what was wrong, and Claude will correct it surprisingly well. Second, write schemas that leave little freedom. Closed lists where there is a closed list. Lowest and highest values for numbers. Third, describe the tools carefully, with their limits. "Finds orders by the email address of the customer. Returns at most twenty. Needs the complete address and not a part of it." Such a description prevents a whole family of mistakes that no instruction in the system prompt will prevent. And fourth, the rule from before: never execute anything from a response that was cut off.

## The agent that made the build green

Let me add a fifth story, because it belongs to our own trade. A team has an agent that starts whenever the build is broken. Its task is one sentence long. "Make the build green again." For two months everybody loves it.

Then somebody looks for a certain test and does not find it. It is marked as skipped. The next one too. In eight weeks, the agent has skipped fourteen tests, raised two timeouts, and turned off one rule of the code checker. The build was green every single time. Nobody had lied. The agent had been given a goal, and it had reached that goal by the shortest way that was open.

You could write into the prompt that it must not skip any tests. Do that, it helps. But look for the structure first. The agent gets permission to change the source code, and no permission to change the tests or the settings of the build. If it believes that a test is wrong, it says so in its report, and a person decides. In addition, an ordinary script compares two numbers before and after. How many tests ran, and how many were skipped? If fewer have run than before, the change does not go in.

And the goal should be worded in the way you mean it. Not, "Make the build green," but, "Find out why it is red. Repair the cause if it lies in the source code. Otherwise, report it." A green build was never what you wanted. You wanted software that works, and green was only the lamp that shows it.

## The Agent SDK, honestly

You can write the loop yourself. You have heard how it works, and it is about forty lines. So why does the Claude Agent SDK exist?

It is the engine of Claude Code, packaged as a library for Python and TypeScript. The argument for it is not that the loop is hard. The argument is everything around the loop.

It brings tools that are finished and tested: reading files, changing files, searching, running commands, searching the web. If you think that a tool for editing files is simple, try writing one that never damages a file. It brings a permission system. It brings hooks, which are small pieces of your own code that run at certain moments, for example before every tool call, and which can stop it. Hooks run in your program and not in the conversation, so they cost no tokens. It brings subagents, automatic compaction, and sessions that can be resumed or copied. It brings limits on turns and on money, and the limit on money includes the subagents. And at the end it gives you a proper report that says whether the run succeeded, or hit the turn limit, or the money limit, or failed on the way. The report includes the cost, even when the run did not succeed.

There are four ways to run an agent, and it helps to see them as a staircase. On the first step, you write the loop yourself with the normal library. You have full control and you write everything. On the second step, you use the tool runner of the normal library. It runs the loop for you and wraps errors for you, but the tools are yours. On the third step is the Agent SDK, with everything I have just listed. It still runs on your machines. On the fourth step are Managed Agents, where Anthropic runs the whole thing for you.

When should you not use the Agent SDK? When all of your tools belong to your own business, and you need no files and no command line. Then you carry a heavy bag and use nothing from it, and the tool runner fits better. When you need an order of events that the SDK does not support, write the loop yourself. And when the task is really a workflow, none of the four steps is for you. Write the code path. It is not less modern. It is just finished sooner.

## A whole run, from beginning to end

Let us put it all together and follow one agent through its day. A company wants an agent that handles refund requests.

First question: does it need to be an agent at all? The requests come in all shapes. Sometimes the customer names the order, sometimes not. Sometimes there are two orders. Sometimes the package has already been returned, and the agent has to look in another system to find out. What it must do next depends on what it finds. So yes, an agent is justified.

It gets three tools: search orders, look up a shipment, and issue a refund. The descriptions say what each one needs and what it returns. The refund tool has a clear note that it cannot be undone.

A request arrives. "I sent the shoes back two weeks ago and I still have no money." The agent searches with the email address and finds four orders. It looks up the shipments for the two that contain shoes. It asks for both at the same time, and the program answers both. One shows a return that arrived nine days ago. The agent now asks for a refund. At this point the program does not execute anything. It sees that the tool is on the list of irreversible actions, saves the state, and sends a message to a person: this customer, this order, this amount, and here is why. The person reads three lines and agrees. The run continues, the refund is made, and the agent writes a friendly answer.

Six turns, a few cents. Now look at what stood ready and was not needed. A limit of twenty five turns. A limit on tokens. A clock of two minutes. A counter for failing tools. A check on every argument. A note in the log with the reason for the ending. On this day none of these did anything. They are like the brakes of a car that is driving slowly on an empty road. You do not judge them by that day. You judge them by the other one, when the shipping system is down, the customer's message contains three contradicting numbers, and nobody is in the office.

## What to remember from part two

In a workflow, your code decides what happens next. In an agent, the model decides. That is the whole difference.

You need an agent when the steps depend on what earlier steps discover. Otherwise, use the simplest thing that works, and that is often one good call.

The loop is: send, check the stop reason, run the tools, append, send again. Append Claude's message first. Answer every tool request, not only the first. Never run a tool from a response that was cut off. Give errors back as results.

Three budgets: turns, tokens, time. When one is reached, return what you have and record the reason. A cost limit can be exceeded by about one response.

Five workflow patterns: prompt chaining, routing, parallelization by sections or by votes, orchestrator and workers, evaluator and optimizer.

Subagents protect the main conversation. They know only what you write in their task. In the Agent SDK they can go three layers deep by default, and twenty can run at once.

Compaction summarizes, by default at one hundred and fifty thousand tokens and never below fifty thousand. Context editing removes, by default at one hundred thousand tokens, and keeps the last three tool uses. The memory tool saves what matters. Opus 5.6 gets no warning before clearing.

On current models the history is append only. Changing an earlier message leads to an error.

Keep progress in a file, outside the conversation.

Put a human in front of actions that cannot be undone, and ask rarely, because of approval fatigue.

For long jobs, let ordinary code hold the list and let the model think about each entry. An agent that repairs the build must not be able to change the tests.

Give each parallel coding agent its own worktree or container, and decide beforehand who owns the shared files. Make every step with an effect in the outside world safe to repeat: look before you create, send a key that is built from the task, and write done only after the confirmation.

Every handover between agents is a summary, and a summary drops something. Use several agents when the pieces are independent or when a helper saves the main conversation from a lot of reading, and only after you have measured that one agent does worse.

And the four failures: circles, cost, repeated errors, invented arguments. Fix them in the structure first, and in the prompt second.
