# Part Ten. Shipping a Model Feature to Users

On a Friday afternoon a developer shows the team something new. You type a question about your invoices into a box, and an assistant answers in full sentences, with the right numbers. Five people try it. It works five times. Somebody says, "Why is this not live yet?"

Six weeks later it is live, and the support team has a new kind of ticket. The assistant told a customer that an invoice was paid when it was not. On Tuesday the provider was slow for an hour, and the whole invoice page took thirty seconds to load, including for people who never opened the assistant. And one customer copied a conversation to a public forum, under the title "their own bot says I am owed a refund."

Nothing in the model changed between the Friday and the six weeks. What changed is that the demonstration had one kind of user, who was friendly, asked sensible questions and knew what the thing was for. Real users are tired, in a hurry, sometimes hostile, and many of them believe what they read on your page because it is your page.

This part is about the distance between those two points. It contains little about models and a lot about product design, and that is on purpose. Most features with a model in them that fail after launch fail on something in this part, and not on anything in the nine before it.

## Should this be a model at all?

Begin with the question that is the cheapest to ask and the most awkward to ask late.

A team wants customers to type a delivery date in their own words. "Next Friday." "The fourteenth." "As soon as possible, but not on Monday." They put a model behind the text field to turn the sentence into a date. It is right in ninety seven cases of a hundred. In the other three, a parcel arrives on the wrong day. A calendar on the page, where the customer taps a day, is right in a hundred cases of a hundred, costs nothing for each use, and answers in no time at all.

A model earns its place when three things are true. The input is language, or something else that is too varied for rules. An error is tolerable, or there is a cheap way to catch it. And somebody will notice when it is wrong.

If you can write the rule, write the rule. If a form, a filter or an ordinary search does the job, use that. It will be faster, cheaper, and the same tomorrow as today. The most senior contribution in a planning meeting is sometimes the sentence, "This is a dropdown."

There is a second form of the question. Should it be this much model? Often the right design has a small piece of model inside a lot of ordinary code. The model reads the customer's message and fills in three fields. Everything after that is the booking code you already had, with the tests you already had.

## Design for the wrong answer

In ordinary software you design the feature, and then you handle the errors. Here, a wrong answer is not an error in that sense. Nothing fails. No exception is thrown. The feature returns something well formed, polite and false, and it will do so for some share of the requests for as long as it exists. You can make that share smaller. You cannot make it zero.

So the wrong answer is part of the design, from the first sketch. For each thing the feature produces, ask two questions. What does a mistake cost? And who is in a position to notice it?

Take autocomplete in an editor. A wrong suggestion costs a glance. The person who sees it is the one who knows what they meant. The mistake is caught in half a second by the best possible reviewer. That is why this kind of feature could be shipped at a quality that would be a scandal anywhere else.

Now take an assistant that answers customers about their contract. A wrong answer may cost money. And the person who reads it is exactly the one who cannot tell, because if they knew the answer, they would not have asked.

Between those two there is a set of design moves, and all of them work by putting somebody or something in a position to notice.

Make it a draft and not an action. The assistant writes the reply, and the support agent sends it. The mistake now passes a person who knows.

Show where it came from. An answer with the sentence from the policy next to it can be checked in five seconds. An answer without one can only be believed.

Make it reversible. A suggestion that can be undone with one key is a different thing from a change that is saved.

And narrow it. An assistant that answers questions about invoices from the invoice data is right far more often than one that answers anything about the company.

## Three levels of freedom

It helps to give the options names, because then a team can argue about them.

On the first level, the feature suggests. A person decides and acts. On the second, it acts after a confirmation. It shows what it is about to do, and somebody says yes. On the third, it acts alone, and people see the result afterwards, or a sample of it.

The mistake is to choose one level for the whole feature. Choose for each kind of action. An assistant in a ticket system may set the category of a ticket alone, propose a reply as a draft, and never close a ticket without a person. Each of those follows from the two questions about cost and about who notices.

And the level is not chosen once. Begin one level lower than you think you need, and record what the people do with the suggestions. If the support agents send the drafts for questions about delivery without changing a word, ninety six times in a hundred, for a month, then you have evidence for moving that one kind of answer up a level. You have also learned that the drafts about refunds are rewritten half of the time, and those stay where they are. Freedom is earned, one category at a time, with numbers from your own product.

## Say what it is

People adjust how much they trust something when they know what it is. So say that this answer was written by a model, where they see it, in plain words. In some places a law requires it. In all places it is what keeps a wrong answer from being taken for the word of the company.

Then be honest about what the feature does not know. The most useful sentence an assistant can say is that it could not find the answer, followed by where the person can get it. You heard in part four that this sentence has to be allowed and counted. In the product it also has to be designed. An empty result needs as much thought as a full one.

Be careful with numbers that look like certainty. A label that says "ninety two percent confident" promises something that most systems cannot keep, because the number was not measured against reality. If you cannot show that answers with ninety two are right about ninety two times in a hundred, do not show the number. Show the evidence, which is the source, the quote and the data that was used. A person can judge evidence. Nobody can judge a number that came from nowhere.

## The waiting

A model answers slowly, compared with everything else on your page. Part one covered the two clocks and streaming. Here is what that means on the screen.

If a person is watching, show the first words as soon as they exist. If the work takes longer than a few seconds and has steps, say which step it is on. "Reading your last three invoices" is better than a spinning circle, and it also tells the user what the feature is doing with their data.

Give them a way to stop. A request that runs for twenty seconds with no cancel button teaches people to reload the page, and then you pay for two.

And decide what is too long. For every feature there is a number of seconds after which the answer is worth nothing, because the person has left. Set that as a time limit in the code, and decide what is shown when it is reached. If the honest number is two minutes, the feature is not a conversation. It is a job. Start it, let the person go on with their work, and tell them when it is done.

## When the model is not there

The provider will be slow on some afternoon. It will refuse requests because you have reached your limit. It will be down for an hour, a few times a year. And on ordinary days, single requests will time out, be cut off at the length limit, or come back as a refusal.

Remember the invoice page from the beginning. The assistant was one box on that page. The page was built so that it waited for the box. So when the provider was slow, a customer who only wanted to download a document waited thirty seconds for a feature they were not using.

That gives you the first rule. A model feature must be able to fail without taking anything else with it. It loads separately. It has its own time limit. If it has failed several times in a row, the code stops calling it for a while and does not make every user wait for the same timeout.

The second rule is a ladder, decided in advance, for what happens when a call fails. Try again once, after a short pause, if the error is the kind that passes. Then a second model, if you have tested your prompts on it. Part one explained why a fallback has to be tested before the day you need it. Then a simpler version of the feature that needs no model: the ordinary search, the plain form, the list without the summary. And at the bottom, an honest sentence. "The assistant is not available at the moment. Your invoices are here."

Each of the four outcomes that are not errors needs a decision as well. An answer that was cut off must not be shown as if it were complete. A refusal must not be parsed as data. An answer in the wrong shape must not be repaired by guessing. And an empty answer needs its own message.

The third rule is the switch. You should be able to turn the feature off, for everybody or for one customer, without a release. It is also the first thing you will want on the morning after a security incident. You will use it more often for a provider's bad afternoon than for an attack.

## The door to a human

A customer of a telephone company has a problem with a bill. The assistant does not understand it. The customer explains again. The assistant offers an article about how to read a bill. The customer types "agent." The assistant says that it is happy to help and asks what the question is. The customer types "agent" five more times, and then leaves, and takes the story to the next dinner with friends.

An assistant that cannot be left is worse than no assistant, whatever its accuracy on the easy questions. So the door to a person is a feature with its own design.

Decide what opens it. The customer asks for a person, in any words. The assistant has failed twice on the same question. The subject is one that you have decided never to automate, such as a complaint, a death in the family or a legal threat. Or the assistant itself reports that it cannot help. The first of these should never be argued with. One request is enough.

Then carry the context through the door. The person who takes over sees the conversation, what the assistant looked up, and a short summary. The customer who has explained the problem three times to a machine should not explain it a fourth time to a human.

And be honest about the waiting. If no person is available until the morning, say so, and take the request anyway.

For internal tools the door looks different, but it is the same idea. The developer can always do by hand what the assistant does for them. A tool that hides the manual way has made itself a single point of failure.

## Feedback you can use

You will want to know how the feature does in real use, and the first idea is two buttons, thumb up and thumb down. Build them. Do not expect much from them. A small share of people press either, and those who do are not the typical ones.

The better signals are things people do anyway. Did they send the draft as it was, change it, or throw it away? How much did they change? Did they ask the same question again in other words, which nearly always means that the first answer missed? Did they copy the answer? Did they ask for a person? Did they close the window in the middle of an answer?

None of these is proof for a single case. Together, over a week, they are a measurement, and you get it without asking anybody for anything.

Two things make the signals useful. Each of them is stored with the identifier of the request, so that from a rejected draft you can get to the exact prompt, the passages that were fetched and the version of everything. And somebody looks. Once a week a person reads twenty of the worst cases, and the instructive ones go into the evaluation set from part nine. Without that step, feedback is a chart on a screen that nobody acts on.

## Rolling it out

Use the order that keeps mistakes small, as you would for any risky change, with one step that is special to this kind of feature.

First your own company. Your colleagues are forgiving, they report in detail, and they will find the embarrassing answers before a customer does.

Then the special step, which is running in the shadow. The feature runs on real requests, and nobody sees its output. It drafts the reply to each ticket, the draft is stored, and the human agent answers as always. After two weeks you can compare thousands of drafts with what trained people really wrote, and no customer has seen a single wrong one. Where a human already does the task, there is hardly a better evaluation, and it costs only the tokens.

Then a small share of real users, with the numbers that must not get worse, from part nine, watched closely, and the switch within reach. Then more.

Two limits belong in the first version and not in a later one. A limit on use for each user and each day, because a public text field connected to a model will be found by people who want a free model for their own purposes. And a limit on spending for the whole feature, with an alarm well before it.

## What one user costs

A feature with a model in it has a property that most software does not have. Every use costs money, and the amount depends on what the user does.

A team adds an assistant to a product that costs twenty dollars a month. On average a user costs them eighty cents in tokens. That looks comfortable. Then somebody sorts the users by cost. One user in a hundred accounts for forty percent of the bill. A few of them cost more than a hundred dollars a month, because they keep one conversation open all day and paste whole documents into it. The average was true, and it hid the users who were losing the company money.

So look at the spread and not at the average, the same lesson as with waiting times. Know what a typical user costs, what a heavy one costs, and what the heaviest costs. Then decide, together with whoever owns the price, what follows. A fair limit that is visible to the user. A higher plan for heavy use. A cheaper model for the long tail of simple requests. A conversation that is summarized after a while and not carried in full.

If you lead the team, bring this number to the product discussion before the launch. "It costs us eighty cents for each user" is the sentence that gets a feature approved. "It costs us between ten cents and a hundred and forty dollars" is the sentence that gets it designed properly.

## What you tell the rest of the company

The last piece is not code at all, and it usually lands on the team lead.

Other people will describe your feature to customers. Sales will say what it can do. Support will be asked why it said something. Somebody in the legal department will be asked whether the company stands behind its answers. If they have to guess, they will guess generously.

So write one page, in plain words, and give it to them before the launch. What the feature does. What it does not do. What data it uses, and where that data goes. How often it is wrong, as honestly as your evaluation lets you say, and what kind of wrong. What a customer should do when it is wrong. And who is called when something serious happens.

Support needs one thing more, and it is a way to see what the assistant actually said. A customer who writes, "Your assistant told me that I would get a refund," should meet somebody who can open that conversation in a minute. Without that, the company can neither stand behind its feature nor correct it.

And treat what the assistant says to a customer as something the company said. Customers will, and in a dispute others may see it the same way. This is the strongest argument for everything earlier in this part: the narrow scope, the visible source, the draft that a person sends, and the door to a human. They are what lets a company put its name on a page where a model writes.

## What to remember from part ten

Ask first whether the job needs a model. If a rule, a form or a search does it, use that, and where a model is needed, keep it a small piece inside ordinary code.

A wrong answer is not an exception. It is a permanent share of the output, so design for it. For each output ask what a mistake costs and who is able to notice it.

Put somebody in a position to notice: drafts before actions, visible sources, reversible steps, and a narrow scope.

Choose the level of freedom for each kind of action: suggest, act after confirmation, or act alone. Start low and move up one category at a time, on evidence from your own product.

Say that a model wrote it. Design the answer for "not found." Show evidence, and do not show confidence numbers that were never measured.

Show progress, allow cancelling, set a time limit, and turn long work into a background job.

A model feature fails alone, never together with the page around it. Decide the ladder in advance: one retry, a tested second model, a version without a model, an honest message. Keep a switch that needs no release.

One request for a human is enough, and the context travels along.

Watch what people do with the output, store it with the request identifier, and let somebody read the worst cases every week.

Roll out to colleagues first, then in the shadow, then to a few users, with limits on use and on spending from the first day.

Look at the spread of cost across users, and not at the average.

Before the launch, give the rest of the company one honest page, and give support a way to see what the assistant said.
