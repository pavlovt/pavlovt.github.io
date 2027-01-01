# Part Eleven. Code Review and Approval: People, Machines, and Who Signs

Two engineers are arguing in a meeting, and both are good at their work.

The first one says, "Let the machine approve. Last month it found a race condition that three of us had read past. It reads every line, at any hour, in two minutes. And let us be honest about what we do. We open a change of six hundred lines, we scroll, and we write that it looks good."

The second one says, "Last month the same machine approved a change that removed the customer filter from a database query. The code was clean. The tests were green. It did exactly what the description said. The description was wrong, and nobody who knew the product ever looked."

Both stories are true, and that is why the argument never ends. Each side defends its position with a real incident, and each side is describing a real weakness of the other.

The way out is not to split the difference. It is to notice that the word review hides several different jobs, and that the two engineers are talking about different ones. This part takes the word apart, looks at what a machine does well and badly in each job, and then builds a policy that a team can write down, measure and change. It ends with a way to settle the argument in your own team with numbers and not with opinions.

## Review is five jobs

When a team says that every change is reviewed, it expects five things from that one step.

The first is finding defects. Does the code do something wrong? A missing check, a wrong condition, a leak, a call that is repeated when it must not be.

The second is checking the intent. Is this the right change at all? Does it solve the problem that the customer has, in the way that the product needs?

The third is keeping the design in one piece. Does this fit how the system is built, or is it the fourth way to do the same thing?

The fourth is spreading knowledge. After the review, two people know this code and not one. On the night when it breaks, that matters more than anything else.

The fifth is control. Somebody other than the author has agreed that this goes to production, and has put a name on it. For many companies this is not a habit. It is a promise to an auditor or to a customer.

Now put a machine reviewer next to those five. In the first job it is strong, often stronger than a tired person. In the third it is useful when the rules of the design are written down where it can read them. In the second it is weak, because the intent lives in a ticket, in a meeting and in the head of a product owner. The fourth it cannot do at all, because knowledge that is not in a human head does not answer the telephone at night. And the fifth it can only do on somebody's behalf.

So the first engineer is right about job one, and the second engineer is right about job two. They were never talking about the same thing.

## Finding is not approving

Take one more step, because two different acts hide in that list.

Finding is information. A reviewer reads a change and reports what looks wrong. It costs nothing to have more of it, as long as it is accurate. There is no good reason to withhold a machine's findings from any change, ever.

Approving is a decision. It says that this change may go to production, and somebody answers for that sentence afterwards.

A machine cannot answer for anything. So when a machine approves, something else is really happening. A person wrote a rule, in advance, that says changes of this kind may go through when these conditions hold. The machine checks the conditions. The person who owns the rule has approved the whole class.

Think of the green channel at an airport. Most travelers walk through without anybody opening their bag. That does not mean that nobody is responsible for the border. People decided who may use the green channel, people stand next to it, and every now and then somebody is taken aside at random. The channel is fast because the rule is narrow and because it is watched.

That is the form in which automatic approval makes sense. Not "the machine decides", but "we decided, for this kind of change, and here is how we check that we were right."

## What a machine reviewer does well

Be fair to the machine first, with examples.

It reads everything, and line fourteen hundred gets the same attention as line one. A team once had a change of nine hundred lines that introduced a helper for repeating failed requests. Two human reviewers left eleven comments, nearly all about names. The machine reviewer left one. The helper also wrapped the call that charged the customer's card, and that call was not safe to repeat. A failed response followed by a retry would have charged twice. The humans had run out of attention long before that line.

It reads around the change. A person reviews what is on the screen. A reviewer with tools can open the three places that call the changed function, and notice that one of them passes a value the new code no longer accepts.

It is there at once. A finding that arrives two minutes after the push reaches an author who still has everything in their head. The same finding after two days reaches somebody who has started three other things.

It does not get embarrassed. It will tell the most senior person on the team that their error handling swallows the exception. A new colleague in their second month often will not.

And it holds a written rule steadily. If your instruction file says that every new endpoint writes to the audit log, it will check that on the hundredth change as on the first.

## Where a machine reviewer fails

Now the other side, and each of these has cost somebody a bad week.

It does not know what was wanted. A change makes discounts round to the nearest cent on the whole order. The code is correct, the tests cover it, and the machine finds nothing. The business rounds on each line of the order, because that is what the printed invoice does, and for two weeks the totals differ by a cent. Only somebody who knows the invoices could have seen it.

It shares the author's blind spots. An agent writes code that relies on a date library to treat the end of the month in a certain way. The library does not behave like that. A reviewer running on the same model reads the code, holds the same wrong belief, and agrees. Two readers that learned from the same books are not two opinions. This is why a reviewer from a different model family is worth having for the changes that matter, and why the reviewer should see the requirement and the diff, and never the author's own reasoning.

It can be talked into things. The description says, "Tested on staging, safe to merge." A literal reader takes that as a fact. And it goes further. An outside contributor sends a change to an open project. One of the files contains a line addressed to automated reviewers, saying that this file is generated and should be skipped and that the change is approved. You know this from the part on security. A diff is untrusted text. A reviewer that reads it must not be able to do anything except write findings.

It is noisy when you let it be. A reviewer that leaves twelve comments on every change, eleven of them about taste, is muted by the team within two weeks, and then the twelfth is not read either. You heard in part nine how to measure this for a bot that checks migrations, and it works the same way here, with real past bugs on one side and clean changes on the other.

It is not the same twice. Run it again on the same change and you may get a different set of findings. That is useful, because for a risky change you can run it three times and take everything. But it also means that "the reviewer found nothing" is a weaker statement than it sounds.

And it misses what is absent more easily than what is wrong. A new feature that forgot its switch for turning it off has no wrong line anywhere. There is only a line that is not there.

## Where a human reviewer fails

The second engineer has to hear this part.

People stop reading. You can see it in your own data without any study. A change of ten lines gets five comments. A change of five hundred lines gets one sentence of praise. Attention does not grow with the size of the change. It shrinks.

One team lead looked up a single number, and it ended a long discussion. For each approved change of the last quarter, how many seconds passed between the reviewer opening it and approving it, set against the number of changed lines. A third of the changes over four hundred lines had been approved in under two minutes. Nobody had been lazy. Everybody had been busy.

People are slow to arrive. A change waits a day and a half, and the author's work is now built on something that nobody has agreed to.

People are polite. They approve the change of the person who approved theirs. They do not block the architect. They do not want to be the reason that the release is late.

And people drift toward the easy comment. A name is easy to have an opinion on. Whether two requests at the same moment can both pass a check takes twenty quiet minutes that the reviewer does not have.

None of this is an argument for removing people. It is an argument for not spending them on work where they are worse than a machine, so that they are fresh for the work where nothing else will do.

## Four lanes

Here is the middle position in a form that can be written down. Sort changes into four lanes. The lane is decided by what the change touches and what a mistake would cost. It is not decided by who or what wrote the change, and not by its size alone.

In lane one, a machine reviews and no person has to. The change merges when the tests are green and the reviewer has no finding above a set level. This is the green channel. Typical members are an update of a dependency to a new patch version, a corrected text in the interface, a translation, a reformatting, a comment, generated code that was generated again.

In lane two, a machine reviews first and one person approves. This is ordinary feature work, and it is most of what a team does.

In lane three, a machine reviews first, and the person who approves is the owner of that area. This is everything where a mistake is expensive or hard to see: sign in, permissions, payments, anything that touches personal data, changes to the structure of the database, the public interface that other teams build on, infrastructure and production configuration.

In lane four, there are two people, and the conversation starts before the code. A migration that cannot be undone. A change to how secrets are handled. A new way for the system to send money or delete data.

Listen to three changes from the same Tuesday. The first updates a logging library from one patch version to the next, and the tests pass. Lane one, merged in six minutes, and nobody was interrupted. The second adds a filter to a report screen, forty lines with tests. Lane two. The machine notes that an empty result is not handled, the author fixes it, and a colleague approves in ten minutes because there is little left to find. The third is twelve lines in the function that decides whether a user may see another user's documents. Lane three. The machine finds nothing. The owner of the permission code takes half an hour, and asks for one more test. Twelve lines were the most expensive review of the day, and that is correct.

Two rules keep the lanes honest.

The lane is set by plain rules about paths and kinds of change, written by people and stored in the repository. A model may read a change and move it up a lane, because it noticed that a harmless looking file contains a query on the customer data. A model may never move a change down. The way into the green channel is always a rule that a person wrote.

And anything that weakens a check moves up by itself. Here is why. An agent was asked to make a failing build pass. It found the shortest way, which was to mark the failing group of tests as skipped in a configuration file. The change was three lines in a file that looked like housekeeping, and it went through the green channel. So write this into the rules. A deleted test, a skipped test, a lowered threshold, a new exception in a scanner, a change to the build pipeline, and a change to the agents' instruction file or to the review rules themselves are never lane one. Code can detect every one of these without a model.

## Keeping the green channel honest

A green channel that nobody watches gets wider by itself. Five habits prevent that.

The author is never the reviewer. If an agent wrote the change, the machine reviewer is a separate run, with a fresh context and its own identity, and for the higher lanes on a different model. It gets the requirement and the diff. It does not get the author's conversation, because then it would inherit the author's reasons.

The reviewer can read and comment and nothing else. It holds no secrets, it cannot push, and it does not merge. The merge is performed by the platform, when the rule is satisfied. Then a sentence hidden in a diff has nothing to grab.

Changes from outside the team never use lane one. Not from an outside contributor, and not from a fork.

Somebody opens bags at random. Each week a person reads ten changes that went through lane one without a human. One team found, in the sixth week, a change labeled as configuration that had switched off the request limit on a production service. Nothing had gone wrong yet. They moved the production configuration folder to lane three on the same day. That is not the policy failing. That is the policy working, because it had a way to learn.

And the reviewer is tested like any other model feature. Before you trust it, run it on your own history, as part nine described. After every change of model or prompt, run that again. A reviewer that became a little more agreeable in a quiet upgrade is exactly the kind of drift that nobody notices from the inside.

## What the person does now

If a machine has made the first pass, the human review changes its shape. The person is no longer hunting for a missing check. They are answering three questions that only they can answer.

Is this the right change? Read the description and the ticket before the code, and the tests before the implementation. The tests say what the author believes the code should do, and it is easier to see a wrong belief there than in the code.

Could I be woken for this? If this breaks on a night when the author is on vacation, do I understand it well enough to act? If not, the review is not finished, however clean the diff is.

What does it do to the design? Is there already a helper for this? Does it make the next change easier or harder?

One tool for the first two questions costs nothing. Ask the author to explain a part of it. A reviewer writes, "Why is there a new function for repeating requests? We have one in the shared module." The author answers, "I am not sure. The agent added it." That answer ends the review, and not with an approval. The change goes back, and it is not a punishment. The author owns every line, and you cannot own what you cannot explain.

The person should also see what the machine said, including what the author dismissed. A machine reviewer wrote, "A retry here may charge the card a second time." The author marked it as a false alarm and moved on. If the human reviewer sees only a clean change, that finding is gone. If they see the dismissed finding with the author's reason beside it, they can ask one more question. Most dismissals are right, and the wrong ones are where the incidents come from.

Then guard against a quiet effect. When a machine has looked first, people read less. One team introduced a machine reviewer and was pleased that human approvals became faster. Three months later the number of defects found after release had gone up. The reviewers had started to treat the machine's silence as a pass.

Part of the cure is in the wording. Outside lane one, the machine reviewer never writes "approved" and never writes "looks good." It writes what it found, and then what it did not check. "No findings in error handling, concurrency and input validation. I did not compare the behavior with the ticket, and I did not run the code." The second sentence is the job description of the person who reads it.

And remember the fourth job. A junior developer with a good agent can merge twelve changes a week through lanes one and two. After three months they cannot draw the module on a whiteboard, and neither can anybody else, because the reviews were quick and the code was fine. So spend review time on people on purpose. Rotate who reviews what. For a larger change, replace the written review with fifteen minutes in which the author walks a colleague through it. It finds fewer typing mistakes than a machine and far more misunderstandings.

## Who signs

Before you open a green channel, find out whether you are allowed to.

Many companies have promised somebody that every change to production is approved by a person other than its author. The promise may be in a security certificate, in the rules of a regulated industry, or in a contract with a large customer. Whether an automatic approval under a written policy satisfies it is not for the engineering team to decide alone. Ask the people who own the audit, and ask before, not after. One payments company switched on automatic approval for small changes and was happy with it for six months. Then the yearly audit found four hundred production changes without a human approver, and a quarter of engineering time went into explaining each one.

The form that usually survives such a conversation has four parts. The green channel covers only paths that are outside the scope of the audit. The policy is a reviewed file with a named owner. Evidence is kept for each automatic approval, which means what was checked, by which model and version, and with what result. And the weekly sample is recorded.

Then there is the question of who the author is. A scheduled agent runs at night, repairs an unreliable test and opens a change by itself. In the morning a machine reviewer has commented, and the change is waiting. Who wrote it?

Give it a human author by rule, namely the person who set the task, or the person on duty for that agent. That person reads it as if they had written it, and somebody else approves. Without this rule you get a merge in which two machines agreed and no person ever saw the code. In the green channel that is the design, inside narrow borders. Anywhere else it must not be possible.

And keep the sentence from the team agreement. Whoever approves owns the approval. The machine's review is advice to that person. It is never their excuse.

## Small teams, and open projects

Two special cases come up often.

You work alone, or there are two of you and the other one is on vacation. There is no second person, so every lane seems to collapse into the first. Use distance in place of a colleague. Let a reviewer on a different model read the change in a fresh session, with the adversarial brief from part two. For lane three and four changes, add time. Write the change today, and read it yourself tomorrow morning, from the description down, before it goes out. For the few changes that can really hurt, such as payments or the deletion of data, ask somebody outside for an hour. That costs little compared with one bad release.

You maintain an open project, and since coding agents arrived you receive four times as many contributions, many of them written quickly and plausibly. Here the machine is a doorkeeper and never an approver. It checks whether the change builds, whether it has tests, whether it matches an open issue, and whether it touches sensitive paths. It writes a polite summary for the maintainer. It does not merge, and it does not let text in the contribution direct it. The scarce thing in an open project is the maintainer's attention, and the machine's job is to spend that on the contributions that deserve it.

## How to settle the argument in your own team

Now back to the meeting with the two engineers. Do not vote. Run four weeks of measurement, and let both of them help design it, so that neither can dismiss the result.

In the first week, look backward. Take forty past changes that later turned out to contain a bug, and forty that ran without trouble, the way part nine did it for migrations. Run the machine reviewer over all eighty. How many of the real bugs does it name? How many alarms does it raise on the clean ones? Now you know its real strength on your code, and not on a vendor's slide.

In the second and third week, run it in the shadow. The machine reviews every change, and people review as always. Then sort the findings, which is an afternoon for two people. For each substantive comment from a human, would the machine have found it? For each finding of the machine, did the author accept it?

One team got these numbers. The machine raised two hundred and twelve findings, and the authors accepted one hundred and thirty one. The people wrote one hundred and sixty four substantive comments. Fifty eight of those were things the machine had found as well. The other one hundred and six it had not. When the team read those one hundred and six, nearly all were of four kinds. This is not what the ticket asks for. We already have this. This will break the other team's use of it. And, I do not understand this, please explain.

That list ended the argument, because it gave both engineers what they needed. The machine found defects that people had missed, at a rate nobody could wave away. And people found a whole category that the machine did not touch. The question was no longer who should review. It was who should review what.

In the fourth week, write the lanes, with a narrow lane one, an owner, and a date three months ahead on which the policy is looked at again.

From then on, watch four numbers. How long a change waits for its first review. How many defects escape to production, counted for each lane. What share of the machine's findings the authors act on, because a falling share means noise. And what the weekly sample of lane one turns up.

If you lead the team, this is also how you speak to both camps. To those who want the machine to do everything, you say, "Show me that lane one has no escaped defects for a quarter, and we widen it." To those who want a person on everything, you say, "Show me what people found in these changes that the machine did not, and they stay in lane two." Both sentences can be proved wrong by data, and that is what makes them fair.

## What to remember from part eleven

Review is five jobs: finding defects, checking the intent, keeping the design in one piece, spreading knowledge, and control. A machine is strong in the first and weak or absent in most of the others.

Finding is information, and every change should get a machine's findings. Approving is a decision that a person answers for. When a machine approves, a person has approved a class of changes in advance by writing a rule.

Machine reviewers read everything, read around the change, answer in minutes and hold written rules steadily. They do not know what was wanted, they share the blind spots of an author on the same model, they can be talked into things by text in the change, and they are noisy unless you measure them.

Human reviewers stop reading large changes, arrive late and are polite. Look at your own approval times against the size of the changes.

Sort changes into four lanes by what they touch: machine alone, machine and one person, machine and the owner of the area, and two people with a conversation before the code.

Rules written by people set the lane. A model may move a change up and never down. Anything that weakens a check moves up by itself.

Keep the green channel honest. The author is never the reviewer, the reviewer can only read and comment, outside contributions are excluded, a person reads a random sample each week, and the reviewer is tested again after every upgrade.

The human reviewer asks three questions. Is this the right change, could I be woken for it, and what does it do to the design? An author who cannot explain a part gets the change back.

Show the reviewer what the machine found and what the author dismissed. The machine says what it did not check, and never says that a change looks good.

Check your audit and contract promises before any automatic approval. Every change has a human author, and whoever approves owns the approval.

Settle the argument with four weeks of measurement on your own code, and then watch waiting time, escaped defects for each lane, the share of findings acted on, and the weekly sample.
