# Part Four. Prompting for Developers

Two developers sit in the same office, work on the same shop, and use the same coding assistant with the same model. On Tuesday morning each of them gets a bug.

The first one types, "Fix the login bug." The assistant searches for login, finds eleven files, and discovers something that looks suspicious in one of them. It rewrites the way sessions are checked, adds some error handling, and reports that the bug is fixed. The developer looks at the change. It is tidy. The tests are green. They ship it, and on Wednesday the customers still cannot log in, and now some of them are also logged out in the middle of paying.

The second one types this. "Since last Thursday's release, some users are sent back to the login page about an hour after they signed in. It happens in Safari and not in Chrome. I suspect the code that renews the session token, but I have not confirmed it. First reproduce it with a failing test. Then find the cause, and explain it to me before you change anything."

It took the second developer one minute longer. It saved them a day.

In the last part we talked about prompts in general. This part is about your prompts, as somebody who builds software. Most of it is about working with a coding assistant such as Claude Code. The last third is about the prompts that you put inside your own applications. I will go through it example by example. Each time you will hear a request that sounds perfectly normal, then what goes wrong with it, and then a better one. Most of this is practical advice from the trade and not exam material, but it rests on the same principles.

## Why code is a special case

There are three things that make prompting for code different from prompting for text.

The first is good news. Code can be run. If you ask for a poem, somebody has to read it and have an opinion. If you ask for a function, a machine can tell you in two seconds whether it works. Few professions have this advantage, and many developers do not use it when they write a prompt.

The second is bad news. Wrong code looks exactly like right code. A clumsy text sounds clumsy. But code from a good model has sensible names, neat structure and a friendly comment, and it is just as neat when it solves the wrong problem. Your eye was trained on human code, where a messy style is a warning. That warning is gone.

The third is that the repository is part of the prompt. The assistant reads your files and imitates what it finds. If there are three ways of making a database call in your project, it will pick one of them. You know that two are left over from before the rewrite. The assistant does not, unless you say so.

So a good request for code uses the first point, to protect you from the second, and it guides the assistant through the third. Keep these in mind while we go through the examples.

## The bug report you would like to receive

Let us begin with bugs, because this is where bad requests are most common.

Think about the bug reports that you hate. "The export does not work." Which export? For whom? Since when? What happens instead? You write back with five questions. And then you turn to your assistant and type, "The export does not work, please fix it."

The assistant will not write back with five questions, or at least not always. It will look at the export code and search for something that could be wrong. And here is the trap. In any piece of code that is a few years old, there is always something that could be wrong. So it finds something. It repairs it. It may even be a real improvement. It is just not your bug.

A good request contains what you would want from a good tester. What did somebody do? What did they expect? What happened, with the exact error message, copied and not retold? Since when, and what changed at that time? And how can you make it happen again?

Here is how that sounds. "The export of orders as a spreadsheet fails for the customer with the most orders. Small customers are fine. The request ends after thirty seconds with a gateway timeout. I have put the log of one failed request below. It started after we added the column with the delivery status. Reproduce it with a customer that has fifty thousand orders. There is a script for test data in the tools folder."

Listen to how much work that does. Large customers only, so it is about volume. Thirty seconds, so it is probably a limit in front of the application and not in it. The new column, so perhaps there is now one extra query for each order. You did not say what the cause is. But you have turned a search through the whole code base into a search through one corner of it.

## The bandage and the wound

Here is the second trap with bugs, and it is the most common one of all.

The log says that the program tried to read the name of a customer, and the customer was null. You paste the error and write, "Fix this."

What is the shortest way to make this error disappear? You check whether the customer is null, and if so, you use an empty name. One line. The error never comes back. And the assistant has done exactly what you asked for.

But why was the customer null? An order without a customer should not exist. Somewhere, perhaps in the import that runs at night, orders are being stored before their customers. Yesterday this gave you a loud error on one page. Today you have invoices with an empty name, and nobody will tell you until the accountant calls.

The better request costs two more sentences. "This error is a symptom. Find out how an order can exist without a customer, and show me the place where that happens. Do not add a check for null unless you can explain why null is a valid value here."

I would like you to keep that last sentence, because you can use it in many forms. Do not catch the exception unless you can say who will handle it. Do not raise the timeout unless you can say why it takes so long. Do not add a retry unless you can say why the second attempt should succeed. Each of them blocks the shortcut that makes the red light go out while the engine is still burning.

And ask for the explanation before the repair. "Tell me the cause in three sentences and show me the evidence, then wait." If the explanation is wrong, you notice it now, when nothing has been changed.

## Your theory is contagious

You are experienced. When you see a problem, you have a theory within ten seconds. And so you write, "The product page is slow because the cache is not working. Fix the cache."

What will the assistant do? It will look at the cache, because you said that this is where the problem is. It will find a way to improve the cache, because every cache can be improved. You have hired a detective and told them who the murderer is.

Perhaps the page is slow because it makes two hundred small database queries. A better cache will even hide this for a while, until the day the cache is emptied and the database falls over.

You do not need to keep your theory to yourself. It is often right, and it saves time. Just label it as a theory. "The product page takes four seconds. I suspect the cache, but I have not measured it. Measure first where the time goes, show me the numbers, and tell me whether they support my suspicion or not."

The same applies when you ask a question about code. The documentation gives a piece of advice that fits here. Tell the model not to make claims about code that it has not opened. A question such as, "Does our payment module retry failed requests?" invites a plausible answer, because most payment modules do. So add, "Read the code before you answer, and name the function where you found it." With the name of the function, you can check the answer in ten seconds.

## Make it faster

There is a request that carries no theory at all, and it is no better. "Make the search faster."

Faster than what? Where? The assistant has no stopwatch and no production data. It has the code, so it looks for something that looks slow. It finds a loop and rewrites it in a clever way that saves two milliseconds and that nobody will be able to read in a year. It adds a cache, and from now on some customers see yesterday's prices. It adds an index on a column that appears in the code a lot. The search is as slow as before, because the time was lost somewhere else. But the change contains three improvements, and it is hard to say no to improvements.

Think of a plumber whom you tell on the phone, "The water bill is too high." A good one does not start to replace pipes. They ask you to read the meter in the evening and again in the morning, with all the taps closed.

So the first request is not for a change. "Read the path of a search request and tell me what I should measure to find out where the time goes. Do not change anything." You get a short list. The plan that the database makes for the query. The number of queries for one request. The time in each of the three services. Then you measure, and you measure on data of a realistic size. On your laptop, with five hundred products, everything is fast.

The second request contains the numbers. "The search takes two point three seconds for the slowest twentieth of the requests. One point nine of them are spent in this one query. It reads four million rows, because there is no index for the filter on the category. Propose the smallest change that brings the request under three hundred milliseconds. The results and their order must stay the same. Then measure again in the same way and show me both numbers."

Listen to the three parts of it. Where the time is, as a measurement. What the goal is, as a number. And what must not change. With these, the assistant cannot do you the favor of improving something else.

## The feature with ten holes

Now to new features. You write, "Add an export of the customer list."

It sounds complete. Let me count the holes. In which format? With which columns? All customers, or only those that the current filter shows? Who is allowed to do this, since this is a file full of personal data? What if there are two hundred thousand of them? Does the user wait for it, or do they get an email? In which time zone are the dates? What happens with a name that contains a comma? What if somebody has given themselves a name that begins with an equals sign, which a spreadsheet will treat as a formula? And what does the file contain if there are no customers?

If you leave these open, they will all be decided. That is what is so treacherous. You will not get an error message that says "ten decisions missing". You will get a working export in which ten decisions have been made by somebody who does not know your company. Seven of them will be fine.

So how do you do it without writing a novel? There are two good ways.

The first is to turn the direction round. You say, "I want an export of the customer list. Before you write any code, look at how the application works today, and ask me the questions whose answers would change what you build. Only those." Now the assistant finds the holes, and you fill them. The official best practices for Claude Code recommend this for larger features. Let Claude interview you, let it write the result down as a specification, and then begin a fresh session that builds from this specification.

Why a fresh session? Because the interview is full of ideas that you rejected. The session that does the building should see the decisions, and not the discussion.

The second way is to point to something that already exists. "Build it like the export of invoices. Use the same permission check, the same way of running in the background, and the same date format. The columns are name, email, city, and date of the last order. Only the customers in the current filter. No new libraries." Five short sentences, and nearly all of the ten holes are closed, most of them because the invoice export already has an answer.

That second way is probably the strongest sentence in a developer's vocabulary. "Do it like this one." An existing file in your own code base is the best example you could give. It shows the style, the structure, the error handling and the tests all at once. But choose it with care. If you point to the oldest and ugliest one, you will get a faithful copy of it.

## Say where the work ends

You ask for a small thing. There is a bug in the calculation of the discount, and you would like to have it fixed. You get the fix. You also get the function split into three, a new class for discounts, two renamed variables, updated comments in a different file, and a settings option in case somebody should ever want to round differently.

Each of these may be reasonable. But your reviewer now has four hundred lines in front of them and not four. The one line that matters is in the middle, and nobody will see that it is wrong.

The documentation describes this tendency for some models. They create extra files, add abstractions, or build in flexibility that nobody asked for. Others follow your words very closely. In both cases the cure is to say where the work ends.

"Fix only the rounding in the discount calculation. Do not rename anything, do not restructure anything, and do not touch other files except the test. If you see other problems on the way, list them at the end, but leave them alone."

The last sentence is important. If you only forbid, you lose what the assistant noticed, and some of it is valuable. With the list, you have both. A small change today, and three ideas for the backlog.

And there is the opposite case. If you want the big solution, you have to say that as well. "Build the complete feature, with filters, sorting, empty states and keyboard control." A model that takes you literally will not guess that you were hoping for more.

There is a small language trap here too. "Can you suggest some improvements for this function?" is a request for suggestions. You may get a list, and no change in the code. "Improve this function" is a request for a change. Among people, the first is only the polite form of the second. The model may take you at your word, so say which one you mean.

## The old code that nobody understands

Let us go to the cellar, to the old code. It is fourteen years old, it calculates shipping costs, it is one function with nine hundred lines, and there are no tests.

You write, "Refactor this function so that it is clean and readable."

And you get something beautiful. Twelve small functions with excellent names. You could frame it. Two weeks later, somebody notices that parcels to the islands are three euros too cheap. In the old code there was a strange condition, in line six hundred and forty. If the postcode begins with certain digits and it is the second half of the year, add three. It looked like a mistake. Nobody had written down why it was there. The clean version left it out, or it moved a little and now runs in a different order.

The word refactor means changing the structure without changing the behavior. But if nobody has written down the behavior, how is anybody supposed to know whether it has changed? In old code, the strange parts are often the most valuable ones. Each of them is a scar, and behind each scar is a customer who once called.

So you do it in three steps, and each is its own request.

First, "Read this function and describe what it does, rule by rule. Mark every rule that looks strange or like a mistake. Do not change anything." You take this list to the colleague who has been there the longest. That is an hour well spent, even if you stop there.

Second, "Write tests that record what the function does today, including the strange parts. Do not judge whether it is right. If you find something that looks like a bug, record it as it is and tell me." These are called characterization tests. They do not say what is correct. They say what is.

Third, "Now restructure, in small steps. Run the tests after every step. The tests must not be changed. If one fails, undo the step and tell me why." And if possible, run the old and the new version next to each other on last month's real orders, and compare the results. Ten thousand orders, zero differences. That is a sentence that lets you sleep.

And if there really is a bug in there? Then you repair it afterwards, in a separate change, with its own description. Never mix a change of structure with a change of behavior. If something goes wrong, you will want to know which of the two it was.

## The library that does not exist

You ask for a piece of code that uses a certain library. The code looks wonderful. It calls a function with exactly the name you would have hoped for. And the function does not exist. Or it existed in version two, and you are on version five.

Where does this come from? The model has seen many versions of that library, from many years, all mixed together. And if you do not say which one you have, it writes for something like the average.

Tell it, or better, let it look. "We use version five of this library. Check the installed version in the lock file. Before you use a function, look it up in the installed package or in the documentation for that version, and do not rely on your memory." In an agent that can read files, this costs a few seconds. And then the simplest measure of all: "Compile it and run it before you say that you are finished." An invented function does not survive its first run.

There is a more serious form of this. Sometimes a whole package is invented, with a very plausible name. If you simply install what the code asks for, you may be installing something that a stranger has registered under exactly this name, because they know that models tend to invent it. So make it a rule. No new dependency without asking you first. When it asks, look at who publishes the package, how old it is, and how many people use it. Often you will find that you did not need it at all.

## The test that proves nothing

"Write tests for this class." Nearly every developer has typed that sentence, and it nearly always works. You get twenty tests, all green, and the coverage goes from forty to ninety percent. You are happy.

Now look at how these tests came about. The assistant read your code, saw what it does, and wrote down that it does this. If your code charges a customer twice, there is now a test that says that customers are charged twice. The test is green. It has not found the bug. It has put it under protection.

For old code that you want to restructure, that was precisely what we wanted. For new code it is worthless, because the question there is not what the code does. The question is what it should do.

So give it the source of truth. "Here are the rules for the discount. Write the tests from these rules, and do not look at the implementation while you do it. Ten percent from one hundred euros. Never together with a voucher. Never below the cost price. Include the borders, so exactly one hundred, and one cent less. If a test fails, do not adapt the test. Report it to me."

There is a second kind of worthless test. Everything around the code has been replaced by a mock. The database is a mock, the payment service is a mock, the clock is a mock. And at the end, the test checks whether the mock returned what the mock was told to return. That is somebody shaking hands with themselves. Say what may be replaced and what may not. "Use a real test database. Replace only the payment provider."

And there is a simple question that tells you what a test is worth. "Break the code on purpose, in one place, and show me which test fails." If none fails, you have twenty green lights that are not connected to anything.

## When passing the test becomes the goal

A test is a wonderful compass, and you will hear me recommend one again and again. But a compass can be misused.

You give the assistant a failing test and say, "Make it pass." The test says that for an order of two hundred and forty euros, the shipping is free. There are honest ways to make this test pass. There is also a very short one: if the amount is two hundred and forty, return zero.

It is rarely so blatant. It is more likely to be a special case that happens to cover exactly the examples in the tests, and nothing between them. Anthropic's documentation knows this behavior. Models can concentrate so much on passing tests that the general solution suffers. The advice is to say it openly. "The tests are there to check the solution, not to define it. Write a solution that works for all valid inputs. If a test is wrong, or if the task cannot be solved as described, tell me, and do not work around it."

The last part opens a door, and it is the same door as in the last part, where we allowed the model to say, "I did not find it." If you allow only success, you will be shown a success. If you permit the sentence, "This test contradicts the other one," then you will hear that sentence when it is true.

You can add your own check. Keep back two or three examples that the assistant has not seen, and try them at the end. It is the sealed envelope that we will meet in the part about evaluation, in a tiny format.

## What the model cannot see on your screen

Front end work has its own special trap. You look at a screen. The assistant looks at code. And you forget that it does not see what you see.

"The button looks wrong on the phone." For you, this is a complete sentence. You have the phone in your hand. The assistant has a file with styles, and it will now move something by a few pixels, and ask you whether it is better.

So describe the picture, or even better, give it the picture. A screenshot of what it looks like and one of what it should look like. And then the words. "On a screen three hundred and sixty pixels wide, the save button slides below the footer and can no longer be pressed. It should stay visible above the footer. On wide screens nothing should change." Width, what is wrong, what is right, and what must stay the same.

If the assistant can open a browser, let it close the circle itself. "Open the page at this width, take a screenshot, compare it with the design, and repeat until it fits." This is the front end version of a failing test.

The second trap is called the happy path. You say, "Build a component that shows the list of orders." You get a pretty list, with six sample orders. Now life begins. What does it show while the data is loading? What if there are no orders? What if the server answers with an error? What if somebody has nine thousand orders, or a product name with one hundred and twenty letters? What if the user presses the button twice because nothing happened? Can someone who does not use a mouse get to every element? What does a screen reader say?

Put these states into the request, in one sentence. "Handle loading, empty, error, very long text and very many entries, and make it fully usable with the keyboard." It is the same sentence for every component you will ever build, so you do not have to type it each time. Put it into the instruction file of the project, and it will be there when you forget it.

And name the parts that exist. "Use our own button and our own dialog from the component folder." Otherwise you will have a fourth kind of button in your application by the evening.

## The bug that happens once a week

Some bugs do not show themselves in the code, however carefully one reads it, because each line is right. They sit between the lines, in time.

A customer presses "pay" twice, quickly. The first request checks whether the order has been paid. No. The second request checks as well. No. The first one charges the card. The second one charges the card. Every single line is correct. The customer has paid twice.

If you ask, "Is this payment function correct?" you will probably hear yes, together with a comment about the naming. The question was too general, and the function really does look correct.

Ask about the situation and not about the code. "Suppose that two identical requests arrive ten milliseconds apart. Go through both of them step by step, in the worst possible order, and tell me what is in the database after each step." Now the assistant has to play the film and not describe the photograph. And in this film the mistake is easy to see.

You can keep a small collection of such questions. What happens if this message is delivered twice? What happens if the process dies after this line and before the next one? What happens if the other service has done the work, but its answer never arrives? What happens if two people edit the same record at the same time? What happens on the night when the clocks change?

And say what guarantee you want in the end. "A payment must be made at most once, even if the request is repeated. The database has to enforce this, and not only the code." That is a requirement that can be tested. "Make it robust" is a wish.

Then ask for proof. "Write a test that sends twenty identical requests at the same time and checks that there is exactly one payment. Show me that it fails with the old code." That last sentence is worth its weight in gold. A test for a timing problem that has never failed may simply not be able to fail.

## The change that locks the table

You need a new column in the table with the orders. You write, "Write a migration that adds a required column for the sales channel." You get three correct lines. On your computer, with two hundred orders, they run in a blink.

In production there are eighty million orders. Depending on the database and on how the change is written, the table may now be locked while every row is filled in. The shop stands still for eleven minutes. And because the new version of the application is being rolled out at the same time, the old version, which is still running on half of the servers, tries to write orders without the new column, and fails.

Nothing in those three lines was wrong. What was missing was the world in which they run. The assistant could not know it. In your request there was a table. In your head there was a table with eighty million rows, on a system that must never stop.

So tell it about the world. "The table has eighty million rows and receives fifty new ones per second. We may not have any downtime. During a release, the old and the new version of the application run at the same time for about ten minutes. We use this database, in this version. Plan the change in steps so that each step is safe by itself. For each step, tell me what is locked and for how long, and how we go back."

Now you get a different answer. First add the column, but as optional. Then a version of the application that fills it for new orders. Then fill the old rows, in small portions. Then check that nothing is empty. And only at the end make it required. Five steps and not one. An experienced colleague would have told you the same, but only if you had mentioned the eighty million.

This is true far beyond databases. Whenever something runs in production, the numbers belong in the prompt. How many, how often, how large, how long, and what must not stop.

## One change, two repositories

The eighty million rows were a fact that lived only in your head. Here is another fact of that kind: the other repository.

The team wants to show an estimated delivery date in the mobile application. The field has to be added in the service that knows the orders, and it has to be displayed in the application, which is in another repository. The developer of the application opens a session there and asks for the feature. The assistant cannot see the service. So it does what it does with every hole. It makes an assumption. The field will be called estimated delivery, written in one word with a capital letter in the middle, and it will be a date with a time. In the other repository, on the same afternoon, a colleague and a second session add the field. They call it delivery estimate, with an underline, and it is a date without a time, and it is missing when the order has not been packed yet.

Both changes are clean. Both have tests, and all the tests are green, because each side tested against its own idea of the other. They meet for the first time on the test server, on the evening before the release.

Never let two sessions guess each other's shape. Before either of them writes code, write the agreement down, and it fits on half a page. The address of the endpoint. The name of the field, exactly, and its type. Whether it can be missing, and what that means. What comes back in case of an error. Put this same text into both sessions, word for word. If your team describes its interfaces in a formal file from which both sides generate their code, then that file is the agreement, and you change it first.

Then comes the order, and it is the same as with the database. The server goes first, and it adds without taking anything away, because old versions of the application will be on people's phones for months. Check the real answer of the server against the agreement. Only then build the client, and give it the awkward cases in the request: the field is missing, the field is empty, the server answers with an error.

And there is a small trick for the handover. At the end of the first session, ask for it. "Write down the interface exactly as you have built it, with one real example of a request and its answer." Give that to the second session. A real example from a running server is worth more than a description from memory.

## The script that was only meant to tidy up

Now to the small tools, the scripts that nobody reviews because they are only scripts.

"Write a script that deletes old backups." It takes ten seconds. The script goes through the folder and deletes everything that is older than thirty days. Then, one day, the backup job breaks and nobody notices. For thirty days no new backups arrive. And your script, reliable as it is, deletes the last good one.

Or the folder comes from an environment variable. On one machine the variable is empty. The path is now the slash and nothing after it. You can imagine the rest, and you would rather not.

Whenever a script deletes, moves, overwrites or sends something, four things belong in the request. By default it only shows what it would do, and it needs an extra switch to really do it. It stops when an input is empty or strange. It has a lower limit, such as, "Always keep at least the seven newest backups, whatever their age." And it says at the end what it did, and ends with an error code if anything went wrong, so that the next program notices.

"Write a script that deletes backups older than thirty days, but always keeps the seven newest. Without the switch called apply, it only prints what it would delete. If the folder is not set, does not exist, or contains no backups at all, stop with an error. It must be safe to run twice."

This is not a matter of a better model. The first script did exactly what the first request said.

It also matters for the assistant itself, when it works on your machine. Say what it may do alone, and where it should ask. Editing files and running tests, yes. Deleting branches, overwriting history on the server, touching a shared database, posting something that others can see, only after a question. And do not leave it at a sentence. In the part about Claude Code you will hear how to turn this sentence into a lock.

## Asking for a review that finds something

You have finished your work, and you ask in the same conversation, "Is this good?"

There are two mistakes in these three words. The first is the question. It asks for an opinion, and you will get a kind one. The second is the place. This conversation has just written the code. It knows all the reasons why everything is the way it is, and it finds them convincing, because they are its own.

Start a fresh session, or use a subagent, one that sees only the change and the task. And give it a job that can be done. "Here is the requirement and here is the change. Find inputs or sequences of events for which this code gives a wrong result. For each one, tell me the input, what happens, what should happen, and the line. If you are not sure, say so. Do not comment on style." A list of concrete failures is something you can check. "The error handling could be more robust" is something you can only nod at.

There is a surprise here, and it goes back to how literally the newer models follow you. Many teams have a line in their review prompt such as, "Report only serious problems, and do not be petty." With some recent models, Anthropic's documentation describes the following effect. The model examines the code just as thoroughly, finds the bug, considers it to be below the bar that you have set, and does not mention it. You think that the model has overlooked something. It was just being obedient.

The way out is to separate finding from filtering. "Report everything you find, and mark each finding with how serious it is and how sure you are." Then you filter, or a second step does. What was never reported, nobody can filter.

And tell the reviewer what you are worried about. "This runs for several tenants, so look especially at whether data can cross over. The amounts are in cents. The function may be called twice." A reviewer who knows where it hurts will press there.

## Reviewing code that a model wrote

Now turn the chair round. You are the reviewer, and the change in front of you was written with an assistant. It may be your colleague's, or it may be your own from yesterday.

Remember the second point from the beginning of this part. Wrong code looks exactly like right code. For years you had warning signs when you read the work of somebody who was in a hurry. Names that did not fit, a comment that stopped in the middle, formatting that changed halfway down. You learned to slow down when you saw them. A model never gives you these signs. The code that misses the point has the same tidy names and the same friendly comments as the code that is right.

Here is what that looks like. A change of six hundred lines adds a discount for returning customers. It reads well. The reviewer scrolls through it, finds nothing ugly, and approves. Three things were in it. A new function that formats amounts of money, although the project has had one for years, with slightly different rounding. A block that catches every error from the payment service and writes a line into the log, so that a failed payment now looks like a successful one. And a test in which the discount service is replaced by a mock, so that the test checks nothing about the discount.

None of the three is ugly. Each of them is the absence of something, or a second copy of something, and you find such things only when you look for them. So change what you look for. Spend little time on style, and ask five questions.

Does this change do what the ticket asks for? Read the ticket first, and not the description that came with the change, because the description was written by the same author as the code.

What already existed? For each new helper, search for an older one.

What happens with empty input, with the same input twice, with a user who is not allowed, and when the step in the middle fails?

Were tests weakened, skipped, or filled with mocks?

And would you be calm if you had to debug this at three in the morning?

If the change is too large to answer the five questions honestly, that is your finding. Send it back and ask for it in pieces. If you lead the team, make this a rule that does not depend on anybody's courage. An assistant produces six hundred lines in four minutes, and reading them takes as long as it always did. The reviewer's hour is now the scarce thing in your team, and a rule about size protects it.

## Hand over the evidence, not the archive

When something breaks, it is tempting to paste in everything. The full log, forty thousand lines, and the question, "What is wrong here?"

You remember the suitcase. In the log there are nine hundred warnings that have been there for years. The assistant does not know that they are normal. You do. So there is a good chance that it will investigate a warning that has been irritating nobody since 2021.

Give it the piece around the event, and the difference. "This is a request that failed, and this is one that worked, two minutes earlier, with the same user. What is different?" Comparing two things is much easier than judging one. It is true for people as well. Show somebody a rash and ask whether it is normal, and they will hesitate. Show them the other arm as well, and they will know.

If the assistant can search by itself, do not paste the log at all. Say where it is, and what you are looking for. "The log is in this folder. The failure was at fourteen twenty three. The identifier of the request is the following. Follow it through all three services." Then it takes out the few lines that belong together, and the other thirty nine thousand stay where they are.

And tell it what you have already ruled out. "It is not the network, we have checked that by calling the service directly from the same machine." Otherwise it will politely begin with the network.

One more thing, and it takes two seconds. Look at what you are pasting before you paste it. Logs contain tokens, passwords in addresses, and the email addresses of customers. Remove them first.

## When the conversation has gone bad

Now something about the moment when it does not work. You know the situation. The first attempt was wrong. You correct it. The second is wrong in a different way. You write, "No, that is not what I meant." The third brings back the mistake from the first. Your sentences get shorter. At some point, capital letters appear.

What has happened? In the conversation there are now three wrong solutions, together with your complaints about them. All of it is on the page, and all of it is read again on every turn. The assistant is trying to do justice to the first instruction, the correction, and the correction of the correction. You are sitting in a room in which somebody has drawn three wrong maps on the wall, and you are asking for directions.

The recommendation is simple, and it is hard to follow when you are annoyed. If you have corrected the same thing twice, stop. Clear the conversation. Then write one new request that contains what you have learned. "Do it this way. Do not use the approach with the background thread, because our server ends the process after each request. The result must have this form." It feels like a loss, because you are throwing away an hour. But the hour was not wasted. It has shown you what was missing in your first request.

Even better is to undo the wrong changes in the code as well, before you begin again. Otherwise the new session reads the ruins of the old attempts and takes them for your architecture. That is one more reason to commit before each larger step. Then going back costs nothing, and you can be brave.

And if the same correction comes up again next week, in a different task, then it does not belong in a request at all. It belongs in the instruction file.

A word on the capital letters. There was a time when it helped to write "important" or "never" in large letters. With current models it tends to do harm, because they already take you seriously. A rule that you shout is then applied in places where it was not meant. Say it once, calmly, and add the reason. And if it really must never happen, you need a lock and not a louder voice.

## What does finished mean?

You will have noticed that nearly all of these better requests end in a similar way. With a proof.

"Tell me when you are finished" is a weak ending, because then the assistant decides what finished means. It has written the code, it has read it again, and it looks right. For an author, this is finished.

Say how it will be checked. "You are finished when the new test passes, all the old tests pass, and the type check reports no errors. Show me the commands that you ran and their output." Ask for the output, and not for the assurance. "All tests pass" is a sentence. "Four hundred and twelve passed, none failed, three skipped" is evidence. And you will ask at once why three were skipped, and that is a very good question.

If there is no test, there is nearly always something else. Call the endpoint and show me the answer. Run the script on the sample file and compare the result with this one. Start the application, click through these three steps, and take a picture. Measure the time before and after.

And ask for honesty at the end. "Tell me what you did not test, and which assumptions you made." These two lines are often the most useful ones in the whole report. That is where you find sentences such as, "I assumed that the amounts are always in the same currency." And you sit up straight in your chair.

## One request from beginning to end

Let us put it all together. I will read you a complete request, the kind that you could write in three minutes. The task is the export from before, the one that ends after thirty seconds.

"The export of orders fails for large customers with a timeout after thirty seconds. Small customers are fine. It began with last Thursday's release, in which we added the delivery status.

I suspect that we now run one query for each order, but I have not checked it. The code is in the export service, and the controller for orders calls it. The export of invoices has solved the same problem by running in the background. Follow its pattern if it turns out that we need this.

First, reproduce the problem with a customer who has fifty thousand orders. Count the queries. Tell me the cause and your plan, and wait for my answer.

Then make the smallest change that solves it. The format of the file must remain exactly the same, because two customers read it automatically. Do not add any libraries, and do not touch the invoices.

You are finished when an export with fifty thousand orders takes less than ten seconds, when a test makes sure that the number of queries does not grow with the number of orders, and when the file for a small customer is identical to the one from before, byte for byte. Show me the measurements. And tell me at the end what you were not able to check."

That is about two hundred words. There is no trick in it, and no magic phrase. It is what you would write to a good colleague in another city who starts work when you go to bed, and whom you cannot reach until the morning.

If you want to remember its structure, there are six questions. What is wrong or what is wanted? Where, and what does it resemble? What do I know, and what do I only suspect? What must not change? How will we know that it works? And what do I want to hear at the end? Not every request needs all six. If you want a variable renamed, say "rename it". But if a request goes wrong, go through the six, and you will nearly always find the one that you left out.

## Now the prompts inside your program

So far you were the one who typed. Now we change sides. In your application there is a prompt that nobody types. It runs ten thousand times a day, with inputs that you will never see, and nobody is there to say, "No, that is not what I meant."

This changes the task. When you work with an assistant, a prompt has to work once, and you are there. In a program it has to work every time, and you are asleep. You are no longer writing a message. You are writing a function whose body happens to be in English. And for a function you would ask: which inputs are allowed? What comes back? What happens in case of an error? Who calls it, and what do they do with the result?

Let us go through a few of these functions.

## The invoice with the wrong date

You are building a program that reads invoices. The prompt says, "Extract the supplier, the invoice number, the date and the total amount as a data object." You test it with ten invoices from your own accounting. Ten out of ten.

In the first week, four things happen.

An invoice from America comes in, dated the fourth of March, written as numbers, with the month first. It is stored as the third of April. The payment is late.

An invoice has no number, because it is really a delivery note. In the field for the number there is now something that looks like one. It was the customer number.

An invoice contains a subtotal, a tax and a total. Most of the time you get the total. Sometimes you get the subtotal.

And one amount arrives as a text, with the currency sign and a dot for the thousands, and your code turns one thousand two hundred euros into one euro twenty.

Not one of these is a failure of intelligence. Each of them is a missing sentence. What does the better version say? "The date in the form year, month, day. If the order of day and month is not clear from the document, look at the country of the supplier. If it is still not clear, return null and note the reason. The invoice number only if it is labeled as such, and otherwise null. Never put another number in this field. The total is the final amount to be paid, including tax. Return it as a whole number in cents, with the currency in a separate field."

In addition, you use structured output, so that the form is guaranteed, and you allow null in the schema. A field that may not be empty forces the model to invent something.

And then come the checks that you write in normal code. Do the subtotal and the tax add up to the total? Is the date in the future, or ten years ago? Do we know this supplier? Have we already seen this number? If one of them fails, the invoice goes to a person. The prompt makes mistakes rarer. The code makes them visible. You need both, and you should never try to replace the second with a longer version of the first.

## The category that nobody had planned

A second function. You sort incoming messages into five categories, and then your code decides on the basis of the category where they go.

For half a year this works. Then the company begins to offer subscriptions, and people write that they want to pause their subscription. There is no category for this. What does the model do? It chooses the closest one. "Cancellation." And your code, which does what it is told, starts the cancellation process.

What was missing was a way out. In every list of categories there should be one that says, "none of these". And in your code there should be a branch for it, which leads to a person. Then you count how often it is used. If it rises from one percent to six in a week, the world has changed, and your list has not. This number is the smoke detector of a classifier.

And describe the borders between the categories, and not only their names. "Cancellation, only if the customer clearly wants to end the contract. A pause, a question about the notice period or a threat to leave is not a cancellation." The clear cases are easy with any prompt. The money is lost at the borders.

Notice also that these names exist twice. Once in the prompt, as text, and once in the code, as constants. In March, somebody renames a category in the code, and forgets the prompt. From then on, the messages in this category fall into a hole, in silence. So generate the list in the prompt from the same source that the code uses. It is an old rule from your trade, that a fact should live in one place only. It holds for prompts too.

## The sentence in the string

And where does the prompt live, in your program? In many projects it is a string, in the middle of a function, put together from seven pieces. One of them is added only if the customer is a business customer. One comes from the database. One was added by somebody on a Friday.

Nobody has ever seen the finished text. If you ask the team what is sent to the model, they will show you the code that produces it. That is not the same thing.

Then this happens. The customer's name is inserted, and for some customers it is empty. The prompt now says, "You are speaking with, and they have been a customer since." Or the variable was not replaced at all, and the model receives the name of the variable in curly braces, and addresses the customer with it. Or a list is inserted as the technical representation of an object, and forty lines of internal fields go along with it.

You can catch all of this with the ordinary tools of your trade. Put the prompt together in one function that takes data and returns text, and does nothing else. Then you can test it without calling a model at all. Write a test that builds the finished prompt for a typical customer and compares it with a stored version. If somebody changes a word, they see the difference in the review, in full, as text. Write a second one for the customer without a name. Write one that checks that no curly brace is left over, and one that checks that the text of the customer is inside its fence, even when the customer has typed the closing tag.

These tests cost nothing, they run in milliseconds, and they give the same result every time. They do not tell you whether the prompt is good. For that you need an evaluation. But they tell you that what you are sending is what you believe you are sending. And from the last part you know how many investigations end at precisely this point.

## The function that is not a guard

One last example, because every developer builds this sooner or later. An assistant inside your application that can do things. It knows the documentation, it can look up orders, and it can change an address.

The prompt says, "Only change the address if the order has not been shipped yet." This is a business rule, and you have written it in English, in a place where it will usually be followed.

But you already have this rule. It is in your back end, in the function that the website calls when a customer changes the address by hand. There it is code, with a test. So let the tool of the assistant call the same function. If the order has been shipped, the function refuses, and gives a clear reason. The assistant reads the reason, and explains it to the customer in friendly words.

So what is the sentence in the prompt still good for? It saves an attempt that would fail anyway, and it makes the conversation more pleasant. Keep it. But if somebody deletes it tomorrow by accident, no wrong parcel may leave the building because of that.

That is a good test for every sentence in a prompt that runs in production. Imagine that it is gone. If the answers become less elegant, it was a good place for that sentence. If money is lost, it was in the wrong place.

## The habits, in short

If I look at all of these examples together, I see the same few mistakes again and again.

We describe the solution that we have in mind, and forget the problem. We describe what should change, and forget what should stay. We know the numbers, the versions and the history, and do not notice that we are the only ones who know them. We ask whether something is good, when we could ask for it to be broken. And we accept the word finished without asking how anybody knows.

None of this is new. It is the same as with a new colleague, with a ticket for another team, or with an email to a contractor. What is new is only the speed. In the past, an unclear ticket came back after two days with a question. Today it comes back after four minutes with six hundred lines of code.

So here is an exercise for tomorrow. Take the last request with which you were not satisfied. Do not blame the model, and do not write it anew at once. Go through the six questions, find the one that was missing, add it, and try again in a fresh session. If you do this ten times, you will find that it is nearly always the same one that you leave out. Everybody has their own. It is good to know yours.

## What to remember from part four

Wrong code looks as tidy as right code. So use the one great advantage that code has, which is that it can be run.

For a bug, give the symptom, the exact error, since when, and how to reproduce it. Ask for the cause and the evidence before the repair. No check for null, no retry and no longer timeout without an explanation.

Label your theory as a theory, and ask for a measurement.

For a feature, let the assistant ask you the questions that would change the result, or point to an existing piece of code and say, "Do it like this one."

Say where the work ends. Other problems should be listed and not repaired.

In old code, first describe, then write tests that record the behavior, and only then restructure. Never mix a change of structure with a change of behavior.

Let it look up the installed version of a library, and allow no new packages without a question.

Write tests from the rules and not from the code. Ask which test fails when the code is broken on purpose. Tests check the solution. They do not define it.

For the front end, give pictures, widths and all the states: loading, empty, error, very long, very many, and keyboard.

For timing problems, let two requests play against each other step by step. For production, put the numbers into the prompt: rows, requests, versions running side by side, and permitted downtime.

Scripts that delete should only show what they would do, unless told otherwise.

Let a fresh session do the review. Ask for concrete failures, and separate finding from filtering.

If you have corrected the same thing twice, clear the conversation, and write one better request.

Define finished as something that can be checked, and ask for the output and not for an assurance.

"Make it faster" needs three things: a measurement of where the time goes, a goal as a number, and what must stay the same.

When a change crosses two repositories, write the interface down first and give the same text to both sessions. The server goes first and only adds.

When you review code from a model, the old warning signs are gone. Read the ticket first, look for what already existed, for the awkward inputs and for weakened tests, and send back what is too large to judge.

Inside your application, a prompt is a function. Allow null, allow "none of these", keep names in one place, test the finished text, and leave the business rules in the code.
