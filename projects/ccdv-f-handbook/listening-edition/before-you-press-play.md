# Before You Press Play

This is a book for your ears. It covers the second half of the first volume of the study handbook for the Claude Certified Developer exam, from the chapter on choosing a model to the chapter on evaluation. It was rewritten from the beginning so that it makes sense when somebody reads it to you and you cannot see a page.

That means you will hear no code, no tables, and no questions waiting for an answer at the end of a chapter. Where the printed book shows a piece of code, this one tells you what the code does and why it is built that way. Where the printed book has a table, this one walks you through the rows that matter. You never need to stop walking and look at your phone.

## How the book is organized

There are eight parts. The first is about choosing a model and paying for it. The second is about agents, which are programs where the model decides what happens next. The third is about writing prompts and about deciding what else the model gets to see. The fourth is about prompting for developers, both when you ask a coding assistant to change your code and when you put a prompt inside your own program. The fifth is about tools, and about the Model Context Protocol, which is a standard way to connect tools. The sixth is about Claude Code. The seventh is about security. The eighth is about testing a system whose answers are never quite the same twice.

I assume that you write software for a living, or want to. So next to the soup, the suitcases and the friendly guards you will meet broken builds, slow queries, old code and bugs that appear once a week. You do not need to know a particular programming language.

You can listen in order, and the parts do build on each other. But each one also stands alone, so if a walk ends in the middle of the agents and the next day you feel like security, nothing breaks.

Each part ends with a short section called What to remember. It gathers the facts and numbers from that part that are worth having in your head. If you are preparing for the exam, listen to those sections more than once. They are short enough for the walk to the shop.

## About names, numbers and dates

Software people write names in ways that sound terrible out loud. They use underscores, brackets and capital letters in the middle of words. In this book I say those names as ordinary words. When I talk about the stop reason, for example, I mean a field in the response whose real name is stop, underscore, reason. When you sit down to write code, look up the exact spelling. While you walk, the idea is enough.

Prices are always in American dollars, and always for one million tokens, unless I say something different. A token is a small piece of text, often a word or part of a word. One million tokens on the current models is roughly five hundred and fifty thousand English words, so several thick novels.

The facts about models, prices and limits were checked against Anthropic's documentation at the end of December 2026. They will change. The reasoning around them changes much more slowly, and the reasoning is what most of this book is about. When a number matters for a real decision, check it again on the day you decide.

One more thing about dates. The exam guide was written in July 2026, and an exam always lags a little behind the product. Where an exam question might still expect an older answer, I will tell you both the old way and the new way.

The people and companies in the stories are invented. The mistakes they make are not. They are the mistakes that real teams make, over and over, and hearing about them is a much cheaper way to learn than making them.

This is an independent study book, built from public documentation. It is not affiliated with Anthropic or endorsed by it.

## Beyond one model family

One last note before we begin. Although the exam facts, model names and limits in this book belong to Claude, most of the engineering habits do not. Measuring before escalating to a stronger model, knowing when a workflow beats an agent, curating what enters the context window, writing strict tool contracts, enforcing security in code rather than in prose, and testing changes with statistical evaluations apply just as well to OpenAI models, Gemini, open weight models and every modern coding agent. Where a newer developer practice reaches beyond Claude alone, I will point out what transfers.

Now put the phone in your pocket, and let us begin with a decision that every project has to make.
