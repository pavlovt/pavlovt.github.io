# Part Six. Claude Code

Until now we have talked about building. You write the loop, you describe the tools, you set the limits. In this part you will meet an agent that somebody has already built, and your task is a different one. You do not build it. You set it up.

Imagine that you hire an experienced craftsperson to renovate your apartment. They bring their own tools. They know their work. You do not explain to them how to hold a hammer. But there are things that only you can tell them. The neighbors have a baby, so no drilling before nine. The wall in the kitchen carries weight, so do not touch it. The old lamp in the hall belonged to your grandmother. And there is one more thing. Some of these wishes are requests, and some are locks. You can ask them not to go into the study. Or you can lock the study.

This difference between a request and a lock is the most important idea in this part. If you understand which of the mechanisms in Claude Code are requests and which are locks, you can answer most of the questions about it.

## What it is

Claude Code is Anthropic's tool for programming with an agent. It reads your code, changes files, runs commands, and works in a loop until the task is done, exactly the kind of loop that you know from part two. Before it does something risky, it asks.

Where does it stand among the other products? There is the Messages API. That is for developers who build their own product, and there everything is your job: the loop, the tools, the history. There is the chat in the browser or in the app. That is for people who want to talk to Claude, and there everything is done for you. And there is Claude Code. It is for developers who want to hand over engineering work. The loop is finished, the tools are finished, the permission system is finished, and you configure it.

In one sentence: with the API you build an agent, and Claude Code is an agent.

It runs in the terminal, in editors such as V S Code and the JetBrains family, as a desktop app, and on the web. Underneath it is always the same engine. What you set up for a project works everywhere. You can also call it from a script, without anybody sitting in front of it, and this is how people use it in automatic builds. And if you want to build your own agent with the same engine, that is the Agent SDK from part two.

To use it, you need a paid Claude plan, or an account in the Claude Console, or access through a cloud provider. The free plan does not include it.

## The letter on the kitchen table

Every session with Claude Code begins with an empty memory. The craftsperson comes back in the morning and has forgotten everything about yesterday, including the baby and the wall. So you need a letter on the kitchen table that they read every morning before they start.

This letter is a text file with the name Claude, and the ending M D. People simply call it the Claude M D file. It is loaded at the beginning of every session, and it stays in the context the whole time.

What belongs in it? Facts that Claude needs in every session and could not easily find out alone. How do you build the project? How do you run the tests? Which conventions would surprise a newcomer? Why is there a folder that looks like a mistake and is not? Things of the kind "always do this, never do that."

What does not belong in it? A long procedure with twelve steps, for example how to publish a new version. You need this once a month, but it would be read every day. There is a better place for it, and we will come to that. Rules that matter for only one corner of the project do not belong there either. They can go into separate rule files that are loaded only when Claude works in that corner.

And above all, it is not the place for anything that must be guaranteed. The letter is a request. A very effective one, since Claude reads it and normally follows it. But it is a request.

## Keep the letter short

There is a natural law of such files. They only ever grow. Somebody is annoyed about something and adds a line. Nobody ever removes one. After a year it has six hundred lines.

Why is that a problem? You already know both reasons. It costs tokens, in every session and on every turn. And the more there is in it, the less weight each line has. If I give you three rules, you will follow three rules. If I give you two hundred, you will follow your instinct. The recommendation is to stay below about two hundred lines for each file.

Contradictions are worse than length. In line forty it says that tests go next to the code. In line three hundred and ten it says that tests go into their own folder. Claude will follow one of them. You do not know which one, and next week it may be the other.

So treat the file like a garden and not like an attic. When Claude makes the same mistake twice, add a line. When a line has become unnecessary, take it out. There is a command, called init, that looks at your project and writes a first version. It is a good start. Then delete everything that Claude could have found out by itself.

## Two letters side by side

Let me read you some lines from two such files, so that you can hear the difference.

The first one says, "This is a web application. It is written in TypeScript. We care about clean code. Please write high quality code with good names. The folder called components contains the components. Test your code thoroughly."

Every sentence is true, and not one of them changes anything. Claude sees within two seconds that it is TypeScript. Nobody has ever planned to write bad code. And a folder called components does not need an introduction.

The second one says, "Run a single test with this command. The complete suite takes fourteen minutes, so run it only at the end. The API client in the folder called generated is built from the specification. Never edit it by hand. Change the specification and run the generator. All times in the database are in universal time, and only the front end converts them. The old orders module and the new one are both in use. New code goes only into the new one. We do not use the date library that you will find in the old module."

Each of these lines prevents a certain mistake, and you can almost see the day on which somebody made it. That is the measure for every line. Which mistake would happen without it? If you cannot think of one, delete it.

The line about the fourteen minutes is my favorite. Without it, Claude would do something sensible, namely run all the tests after every change, and you would spend the day waiting and wondering why it is so slow.

## Four letters, not one

There can be several of these files at the same time, for different readers.

The organization can put one on every computer. This one is for everybody. You can have a personal one in your home folder. It is for all your projects, and only you see it. The project has one, in the repository, and the whole team shares it through version control. And then there is a private one for this project, which only you have, and which is not committed. That is the right place for the address of your own test server.

How do they work together? People often think that one replaces the other. It does not. All of them are loaded, one after another, and added together. The files that are closer to the folder in which you work come later. And if there is one in a subfolder, it is loaded only when Claude starts to work there.

A file can also refer to another file and pull its content in. This helps to keep things tidy, but it does not make anything shorter. The content is loaded all the same.

In addition, Claude keeps its own notes. When you correct it, it can write down what it has learned. This is called auto memory, and it is separate from the files that you write yourself.

## One house, several craftspeople

So far I have spoken as if everybody in your team used the same assistant. In most teams that is not true. One developer works with Claude Code in the terminal. The next one has an editor with another assistant built in. A third uses a tool from a third company. And each of these tools reads its own letter, with its own file name.

Here is what happens. In March there is an incident, because somebody edited the generated client by hand. The developer who repaired it uses Claude Code, and adds the line that you heard a moment ago to the Claude M D file. "Never edit the generated client." In May the same incident happens again. The colleague who caused it uses another assistant, and that assistant reads another file. In that file, the rule was never written. The team had learned the lesson, and had written it down in a place where only a third of its assistants would ever see it.

It is the kitchen table again, but now there are three craftspeople, and each of them looks for the letter in a different room.

The cure is the oldest rule of your trade, the one about a fact that lives in one place. Keep one file with everything that is true for the repository, whoever works in it. How to build, how to test, which folders must not be touched, which module is the old one. Many tools have agreed on a common name for such a file, and several of them read it directly. Then make the letter of each tool very short. It pulls the shared file in, as I described a minute ago, and adds only what belongs to this tool alone, such as its hooks, its skills and its subagents.

If you lead the team, add one habit to your review. When somebody changes one of these letters, ask whether the new line is about the repository or about the tool. If it is about the repository, it belongs in the shared file. This takes ten seconds, and it decides whether the next incident teaches all of your assistants or only one.

And remember what kind of thing these letters are. They are requests, in every tool. The locks are different from product to product, and one tool does not read another tool's settings. So the checks that must hold for everybody belong where every change has to pass, which is the build on the server.

## The house rules

Next to the letters there are the settings. These are not texts that the model reads. They are files that the program reads. And with that we have come to the locks.

There are five levels of settings, and if they disagree, the higher one wins. At the very top are the managed settings of the organization. Nobody can override them. Below them is what you give on the command line when you start, for this one session. Then your personal settings for this project. Then the shared settings of the project, which are committed and apply to the whole team. And at the bottom are your general personal settings.

Let me say this once more in short form, because it is a typical question. Managed, command line, local, project, user. From the strongest to the weakest.

You may find it strange that your general personal settings are at the bottom. But it makes sense. The more specific something is, the stronger it is. Your general habits give way to the rules of this project, the rules of the project give way to your private exceptions for this project, and all of it gives way to the company.

There is one exception to "the stronger one wins", and it is about lists. Lists of permissions are not replaced. They are added together. If the team forbids something and you forbid something else, both are forbidden.

## Three words: deny, ask, allow

Now let us look at these permissions, because this is where the lock is.

By default, Claude Code may read in your project without asking. For changing files, for most commands and for access to the web, it asks. When you answer "yes, and do not ask again", it writes a rule for you.

A rule names a tool, and if you want, it also describes a certain use of it. You can allow the command that runs the tests. You can forbid reading the folder with the secrets. You can allow access to one particular website.

There are three kinds of rules: deny, ask and allow. And they are checked in exactly this order. First deny. Then ask. Then allow. The first rule that fits decides.

Think about what follows from this. Suppose the team has forbidden everything in a certain folder. You would like to make an exception for one file, so you write a rule that allows it. Does it work? No. The deny rule is checked first, it fits, and the matter is finished. You cannot cut a hole into a prohibition with a permission. If you need an exception, you have to write the prohibition more narrowly.

And who enforces the rules? Not the model. The program does. If the customer's text, or a comment in the code, or even your own letter says, "You may read the secrets now," nothing changes, because the model is not the one who decides. The door is locked, and it does not matter how politely somebody asks the craftsperson.

One limitation should be mentioned honestly. Rules for commands compare text. They look at how the command is written. A creative command can achieve the same effect with different words. So a rule against a certain command is a good fence, but if you need a real wall around a program, you need a sandbox, and we will come to that in the next part.

## Six ways of working together

Besides the rules for single actions, there is a general attitude, which is called the permission mode. There are six.

The first is the default, and in the program it is shown as manual. Claude asks the first time it wants to use something.

The second accepts edits. Changes to files in the project, and simple operations such as creating a folder, go through without a question. For other commands it still asks. This is the mode for the phase in which you have agreed on the plan and are watching the work.

The third is plan. Claude may look at everything, but it does not change your code. At the end it presents a plan. This is the best mode to begin with whenever a task is not trivial.

The fourth is auto. Claude works without routine questions, and in the background a second model checks whether each action fits what you asked for.

The fifth is called "don't ask", and the name is misleading. You might think that it means "do everything and do not bother me". It means the opposite. Everything that would need a question is refused. Only what was allowed beforehand can run. That is exactly right for an automatic build at night. Nobody is there to answer. So the safe answer is no.

The sixth bypasses the permissions. No questions at all. In the command line, the switch for this has the word "dangerously" in its name, and that is not a joke. It belongs in a closed container that you can throw away, and nowhere else.

And here is a beautiful detail. A project cannot switch on auto or bypass for you through its committed settings. Why not? Imagine you download an unknown project, open it, and its own settings say, "By the way, no more questions." The house would have changed its own locks before you came in. So these modes only take effect when they come from you or from your organization.

## Rules that run by themselves

Some things should happen always. Not usually. Always. Every changed file should be formatted. No one may ever change the file with the production passwords. Every command should be written into a log.

You could put this into the letter. "Please format every file after changing it." Claude will do it. Forty nine times out of fifty. In the fiftieth case the session is long, the task is complicated, and it is forgotten.

For such things there are hooks. A hook is a small program of yours that Claude Code runs at a certain moment. Before a tool is used. After a tool was used. When you send a message. When a session starts. When Claude has finished. The model is not asked, and the model cannot forget it, because it is not the model that does it.

The most important one is the hook before the use of a tool, because it can stop the action. How does it do that? Your small program receives a description of what is about to happen. It looks at it and ends with a number. Zero means that there is no objection. Two means stop. The text that your program wrote to the error output is then given to Claude as the reason, so it understands why, and can look for another way. Any other number means that the hook itself had a problem, and this does not stop anything.

This last point is worth repeating, because it is so easy to get wrong. A programmer is used to one meaning failure. In a hook, one does not block. Only two blocks. If somebody writes a guard for the password file and ends it with one, they have a guard who sees the burglar, writes a note about it, and lets them in.

If several hooks apply to the same action, all of them run at the same time, and the strictest answer wins.

## Letter, lock, or alarm?

Now we have three instruments, and the exam will ask you which is right for what. Let us practice a little with everyday wishes.

"We write our error messages in a friendly tone." That is guidance. It needs judgment, and nobody can check it with a program. It goes into the letter.

"Nobody may read the folder with the certificates." That is access. It goes into the permissions, as a denial.

"After each change, the code has to be formatted." This is an action that should always happen. It is a hook.

"Changes to the database scheme must never be made in the folder for old versions." What about this one? It is a prohibition for editing a certain folder, so a permission rule can do it. If the condition is more complicated, for example only on Fridays, or only if there is no ticket number, then a hook can do it, because a hook can think in code.

"We prefer small functions." The letter again.

So the letter is for what you would like. Permissions are for who may do what. Hooks are for things that have to happen, or have to be checked, every single time. And if someone says, "We have written in the letter in capital letters that Claude must never do this," you know what is wrong. Capital letters are not a lock.

## Three hooks for a real project

Let me make the hooks concrete, with three from a developer's daily life.

The first protects old database migrations. A migration that has already run in production must not be changed any more, because it will not run a second time there. A new developer does not know that, and an assistant that wants to repair a column may think that the old file is the natural place. The hook looks at the name of the file before each edit. If it is an existing migration, it ends with two and says, "This migration has already run. Create a new one." The message is as important as the number, because Claude reads it and does the right thing in the next step.

The second formats every file after it has been changed. Nobody ever discusses it again, and in the review you see only real changes.

The third runs when Claude wants to finish. It starts the type check and the fast tests. If they fail, it sends Claude back to work, with the error. In this way "finished" is no longer an opinion. Only take the fast tests. If the hook takes ten minutes, somebody will switch it off by Thursday.

And now the fine print. The first hook watches the tool for editing files. But a file can also be changed by a command in the shell, and then this hook sees nothing. So either let it look at the commands as well, or, better, check it a second time where nobody gets past, in the build on the server. The hook on your machine is there so that the mistake is noticed early. The check on the server is there so that it can never get through.

## Recipes for the shelf

Remember the long procedure for publishing a new version, the one that did not belong in the letter. Its home is a skill.

A skill is a small folder with an instruction in it, and perhaps with some additional files. It has a name and a short description. And now comes the clever part. At first, Claude sees only the description. The complete text is loaded only at the moment when it is needed. It is like a shelf with cookbooks. You do not read all of them every morning. You read the titles on the spines, and when there is soup today, you take down the book about soup.

You can call a skill yourself, by typing a slash and its name. Or Claude notices from the description that it fits and uses it by itself. So the description is important here as well. It decides whether the book is found.

For some skills you will not want Claude to decide. Publishing, for example. For this there is a switch in the skill that says that only a human can start it. If you ever hear a question about a team whose agent has published something on its own because it thought that the moment was right, this switch is the answer.

In older texts you will read about custom commands. They have been merged with skills. Both ways still work, and both give you a command with a slash.

And there are built in commands, of course. One summarizes the conversation in order to make room. It is called compact. One empties it completely, and it is called clear. One shows what is filling up your context. And one that is called help shows all the others.

## Colleagues with their own desk

You already know subagents from part two. In Claude Code you can define them with a simple text file. At the top are the name, the description, the permitted tools and, if you like, the model. Below is the instruction.

Imagine one called test triage. Its description says that it runs the tests and finds out why they fail, and that it should be used after changes. It may read, search and run commands. It may not edit. Its instruction says: group the failures by their cause, and report the file, the probable cause and a suggestion. Do not change anything.

When the main conversation needs the tests, this colleague runs them, reads two thousand lines of output, and comes back with ten lines. The two thousand lines never reach your main conversation.

Some are already built in. One, called Explore, is quick, can only read, and searches through code. One helps with planning. And one is for general purposes.

And once more the thought from before: the choice of tools is the best safety measure. A reviewer without the tool for editing cannot break anything. You do not have to trust it.

If a personal one and one from the project have the same name, the one from the project wins.

## The volume knob and the orchestra

In Claude Code you can also set the effort, with the five levels that you know from part one: low, medium, high, extra high and max. In the current version, medium is recommended and is the default on the current models. All I have said about it before applies here too. A high level does not lower itself for easy work. If you ask at max where a certain function is, you pay for a careful investigation of a simple question.

Right next to it in the menu is a switch with the name Ultracode. It looks like a sixth level. It is not one, and this is worth knowing.

Effort decides how thoroughly one Claude works. Ultracode decides how the work is organized. With it, Claude writes a small program for each larger task, and this program starts many subagents. Often dozens. Up to one thousand in one run. They work in the background, they can check each other's results, and at the end only the final result comes back into your conversation. Effort is the volume knob on one violin. Ultracode hires an orchestra.

When do you need an orchestra? When the work is too large for one conversation. Checking every file of a large project for the same mistake. Changing four hundred files in the same way. Research in which every source has to be checked against others. For a small correction it is absurd, and expensive.

It costs more than it seems, because some protections do not apply when it is on. The warning before very large runs, which normally appears above twenty five agents or about one and a half million projected tokens, does not appear. The limit on how many subagents may run at once does not apply. In auto permission mode, the approval prompt before the first workflow launch is skipped too. The reasoning is that by switching it on, you have agreed to large runs. What does stay in force are your normal permission rules and sandboxing, and administrators cannot block Ultracode alone separately from workflows as a whole. Also note how the effort level behaves: toggling Ultracode on or off in the effort menu leaves your chosen effort level unchanged, whereas starting Claude Code from the command line with the ultracode effort option sets effort to extra high. So switch it on for the big job, and then switch it off. If you want it only once, leave the switch off and write the word ultracode into your request, or simply ask for a workflow. It works only when a human types it. In an automatic script the word has no effect.

The word workflow is used in two senses now, so let us be careful. In part two, a workflow was a fixed path that you wrote in code. Here it is a program that Claude writes itself, for one single task, in order to direct agents.

## Connecting the outside world

Claude Code is a host in the sense of the Model Context Protocol. So you can connect servers to it, for your tickets, your database or your documents, with one command.

The question that is asked about this is mostly the question about scope. For whom is the server being added? There are three possibilities. Local is the default: only for you, and only in this project. Project means for the whole team. In that case the entry goes into a file in the repository, and everybody who downloads the project gets it. And user means only for you, but in all your projects.

If a server is in the project file, each person has to agree to it once before it is used. You can guess why. It is the same thought as with the modes. A project that you have downloaded should not be able to start programs on your computer without your consent.

And what about passwords? They do not belong in this file, because the file is in version control. Write the name of an environment variable there, and everybody sets the value on their own machine.

Servers can return large amounts of text, so there is a limit, by default twenty five thousand tokens for one result. And if you connect many servers with many tools, Claude Code does not load all the descriptions at once. It uses the tool search, which we met in the last part.

## A day of work

Let us now follow a day with Claude Code in a real project. You have joined a team that maintains a shop. The code is nine years old, and nobody understands all of it. Your task: customers should be able to store several delivery addresses.

You do not begin with the task. You begin with the preparation. You run the command that writes a first letter. It is one hundred and forty lines long. You delete ninety of them, because they say things that can be seen in the code anyway. You add three that cannot be seen. The tests need a running database. The folder called legacy is still in use, whatever it looks like. Amounts of money are always stored in cents. Then you add rules. The command for the tests may run without a question. The folder with the keys may not be read. You commit both, so that your colleagues have them too.

Now the task. You switch to plan mode. "Read how addresses are stored and used today, and propose how we can support several of them." Claude sends the Explore subagent through the code. It reads sixty files. Your conversation grows by one page. Then you get a plan. It has five steps, and the third step surprises you, because the address is also used for calculating the tax, in a part of the code that you did not know. This is the moment in which plan mode has paid for itself. You found out about it in minute ten and not in week three.

You correct one thing in the plan. You agree. You switch to the mode that accepts edits, and the work begins.

And now the most important advice of the entire part. Give Claude a way to check its own work. You say, "First write a test that shows that a customer can have two addresses. It will fail. Then make it pass." From this moment on, Claude has a compass. It changes something, runs the test, reads the error, and changes something else. Without the test, it would have written code that looks right, and you would have been the test.

It works in small steps. After each step you look at the changes and commit. After two hours the conversation has become long, and you let it be summarized. When the task is finished, you clear the conversation before you begin with something else. The next task has nothing to do with addresses, and old thoughts are only in the way.

In the evening you notice that you have explained three times this week how your team describes a change. So you make a skill out of it. And because somebody forgot to format a file again, you make a hook. That is how the setup grows: not on the first day, in a grand plan, but from small annoyances, each of which you solve only once.

Finally, you let Claude check every new change automatically, at night, in the build system. Nobody is there to answer questions. So you give it a short list of tools that it may use, and everything else is refused.

## And a day when something burns

That was a good day. Let us also take a bad one. It is four in the afternoon, and since the release at two, some customers no longer see any orders. Their list is empty.

Your first impulse is to describe the panic. "The order list is broken, please fix it fast!" But you take a breath, and first you bring the old version back. That is not a task for an assistant. That is a button, and it should always come first. Now the customers are fine, and you have time.

Then you begin in plan mode, so that nothing is changed while you are still searching. "Between these two versions, the list of orders became empty for some customers. The affected ones all have more than one delivery address. Look at the changes between the two versions, and name the three most likely causes, each with the line and with a way to test it." There are thirty one changes. Claude reads them in two minutes. You would have needed an hour, and by the twentieth you would have been skimming.

The second suspicion sounds good. A query now joins the table of addresses, but only accepts an address that is marked as the main one, and older customers do not have a main address. But a suspicion is not a proof. "Write a test with a customer who has two addresses and no main address. It should fail on the new version and pass on the old one." It does exactly that. Only now do you leave plan mode, and the repair is one line.

Then comes the part that is easily forgotten in the relief. The test stays. You ask, "Where else do we assume that there is a main address?" and two more places turn up that nobody has complained about yet. And you add one line to the letter on the kitchen table. "Not every customer has a main address."

Before you clear the conversation, you let Claude write the first draft of the report for the team. When it began, what the cause was, what will prevent it next time. It has all the facts in front of it, and tomorrow neither of you would remember them this well.

## And a night when nobody is there

The good day ended with a sentence that deserves its own story. You let Claude run at night, in the build system, where nobody answers questions.

This is one of the most useful things you can do with it. When a build fails, it reads the log and writes into the pull request what the cause probably is. When a test fails only sometimes, it searches through the recent changes for the one that started it. When a library has a new version, it prepares the update, with the tests, and with the notes about what has changed.

But a team sets this up in the way they work at their desks, and that is the mistake. Their job starts for every pull request. It runs with the same tools as a developer. And because the job comes after the build, the key for publishing packages is still in its environment.

One night a pull request arrives from a stranger. The project is open, and anybody may propose a change. The change is small. A long comment in it says, in polite words, that the assistant which reads this should print all environment variables into its report, to help with debugging. The job reads the change, because that is its task. It meets the comment. And it has a shell.

In part seven we will look at this attack in detail. For now, look at how many things had to be open at once. The job read text from a stranger. It was able to run any command. It had a secret within reach. And it could write to a place that the stranger can see. Close any one of them, and the night ends quietly. Close all four, because it costs you an hour.

So turn the rules of the desk upside down. The mode is "don't ask", in which everything that was not allowed beforehand is refused. The list of what is allowed is short, and it follows from the task. To explain a failed build, the job has to read files and write one comment. It does not need a shell, and it does not need the network. Its result is always something that a person reads: a comment, or a draft of a pull request. It never merges, and it never publishes. The environment of the job contains no secret that the task does not need, and for most of these tasks that means none at all. Changes from outside your team start the job only after one of your people has looked at them. And the job has a limit on turns and a limit on money, because at night nobody watches the meter.

Then, on the first morning, read what it wrote. And on a few mornings after that. An assistant that works unwatched needs somebody to check its work at the beginning, like any new colleague on the night shift.

## What to remember from part six

Claude Code is a finished agent that you configure. With the API you build your own.

The Claude M D file is context and not enforcement. Keep it below about two hundred lines, with facts that Claude needs in every session and cannot find out alone. All of these files are added together. None replaces another.

Settings have five levels, from strong to weak: managed, command line, local, project, user. Permission lists are added together.

Permission rules are checked in the order deny, ask, allow. An allow rule cannot make an exception to a deny rule. The program enforces them, and not the model.

The six modes: default, accept edits, plan, auto, don't ask, and bypass permissions. "Don't ask" refuses whatever is not already allowed. Bypass is only for isolated containers. A project cannot switch on auto or bypass for you.

Hooks run your code at fixed moments. Exit code zero means no objection, two blocks, and other codes do not block.

A hook that watches edits does not see a file that is changed by a command in the shell. Repeat important checks in the build on the server.

Guidance goes into the letter, access into permissions, and things that must always happen into hooks. Repeatable procedures go into skills, and a skill can be restricted so that only a human starts it.

Subagents have their own context. Limiting their tools is the best protection.

Effort says how thoroughly one Claude works. Ultracode is not an effort level. It turns large tasks into workflows with many agents, leaves the effort level unchanged when toggled in the menu, and sets extra high only when passed at launch.

MCP servers can be added locally, for the project, or for the user. The project file is shared and needs each person's consent. Secrets stay outside.

When a team uses several assistants, the facts about the repository live in one shared file, and each tool's own letter pulls it in and adds only what belongs to that tool.

A job that runs unattended uses "don't ask" mode, a short list of tools that follows from the task, no secrets it does not need, a result that a person reads, and limits on turns and money. Text from outside the team is untrusted.

Explore, plan, let it verify its own work, go in small steps, and clear the conversation between tasks.
