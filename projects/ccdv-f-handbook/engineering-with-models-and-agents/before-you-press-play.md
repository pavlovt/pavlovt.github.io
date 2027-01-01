# Before You Press Play

This is a book for software developers who want to listen while they walk, commute or rest their eyes from a screen. It is about building and working with modern artificial intelligence models and agents as cleanly, cheaply and safely as the rest of your engineering craft.

There is no code in this book, no tables, no diagrams and no exam questions waiting at the end of a chapter. Where a printed book would paste a snippet of code, this one explains what the code does, where the trap sits, and why the boundary belongs there. Where a printed book would show a table of options, this one walks you through the choices that actually change a decision. You never need to stop walking and look at your phone.

## Who this book is for

I assume that you write software for a living, and I have two listeners in mind above all. One is the senior developer who is asked to judge designs, large migrations and other people's pull requests. The other is the team lead who has to decide how eight people will work with these tools. Newer developers are welcome too, and nothing here needs more than ordinary experience. You have dealt with flaky tests, slow database queries, pull requests that grew too large, production incidents at awkward hours and old modules that nobody wants to touch. You do not need to use any single programming language or any single AI vendor.

This book is not an exam guide. You will not hear study tips, legacy deprecation trivia, or lists of model prices to memorize. Those details expire in months. What lasts is the engineering reasoning: how to decide what a model should do and what ordinary code should do, how to write a prompt that removes guesses, how to stop an agent from running up a bill or skipping your tests, how to keep untrusted text away from your permissions, and how to measure whether a change made your system better or worse.

## Why Claude is the anchor, and not the cage

Every concrete example needs a real home. Throughout this book I use Claude as my primary concrete example, because it gives us a coherent family of models, clear caching rules, a mature tool protocol and a well known coding agent called Claude Code.

At the same time, most teams do not live inside one single vendor forever. You might use Claude for deep architecture work, an OpenAI model or Codex for a second opinion or a fallback, Gemini when you want another model family or massive media inputs, and an open weight model on your own hardware when data cannot leave your building. So whenever an idea behaves differently across ecosystems, I will name the contrast plainly. Prompt caching works slightly differently across providers. Reasoning effort dials carry different names. Repository instruction files are shared across tools under different file names. Evaluation judges work best across different model families. Learning the principle once lets you switch tools without relearning your craft.

## How the twelve parts are organized

There are twelve parts, arranged in the order a working developer actually meets these decisions.

Part one covers model economics, capability tiers, context windows, caching, batching, reasoning effort, latency, fallbacks and the true cost of a finished job.

Part two comes straight to your daily desk: prompting coding assistants. It walks through bug reports, root causes, specification interviews, legacy refactoring, tests, race conditions, database migrations, cross repository contracts, performance profiling and code review.

Part three flips sides and looks at the prompts that live inside your own software, where nobody is sitting at the keyboard to correct a mistake. It covers specifications, context engineering, structured outputs, schema evolution, unknown categories and unit testing your assembled prompts.

Part four is about the knowledge you bring to a model. It covers when you need a search at all, how to cut and index documents, searching by meaning and by exact words, keeping an index fresh, permissions on retrieved text, measuring the search apart from the answer, memory about a user, and why training a model is rarely the way to teach it facts.

Part five is about workflows, agents and multi agent systems. You will hear the core tool loop, production budgets, the five workflow patterns, subagents, context compaction, parallel coding worktrees, crash recovery, human checkpoints and the classic agent failure modes.

Part six covers tools and the Model Context Protocol, the open standard for connecting models to external systems. It focuses on tool descriptions, blast radius, dry runs, error routing, strict schemas, approval gates and scaling past schema bloat.

Part seven looks at operating coding agents across a whole team, locally and in continuous integration, covering portable repository instructions, permissions, deterministic hooks, skills, subagents and unattended build pipeline jobs.

Part eight is security, privacy and trust boundaries. It covers prompt injection, the lethal trifecta, enforcing permissions in code, supply chain attacks on coding agents, workstation secret hygiene, logging, output validation and multi tenant isolation.

Part nine covers evaluation, observability and debugging. You will learn how to replace brittle exact match tests with statistical evaluations, build sealed holdout sets, calibrate model judges, evaluate coding agents on real repository commits, debug six suspects in order and run honest experiments in production.

Part ten is about shipping a feature with a model in it to real users. It covers deciding whether a model is needed at all, designing for wrong answers, levels of freedom, waiting, what happens when the provider is not there, the door to a human, feedback you can use, a careful rollout, and what one user costs.

Part eleven is about code review and approval, and the argument over whether people or machines should do it. It takes review apart into five jobs, shows where machine reviewers and human reviewers each fail, sorts changes into four lanes by risk, and ends with a way to settle the question in your own team with four weeks of measurement.

Part twelve is for the person who leads the team. It covers which work to hand to an agent and which to keep, the first ninety days of a rollout, the review queue, who is responsible when an agent's change fails, architectural drift, documentation that agents read, onboarding and hiring, honest metrics and estimates, licenses and audit, and a shared team library of evaluations, skills and hooks.

You can listen straight through, or jump straight to the part that solves the problem sitting in your backlog today. Each part ends with a short section called What to remember, which gathers the core habits so you can revisit them on a short walk.

## About spoken names and numbers

Code identifiers sound awful when a voice reads underscores, slashes and brackets aloud. Throughout this book I say names as ordinary spoken words. When I mention a model family, a permission mode or a protocol message, listen for the idea rather than the exact punctuation. When you sit back down at your editor, look up the current spelling and current prices for whichever provider you are using.

When I quote a concrete ratio or dollar example, treat it as an illustration of the shape of the math rather than a permanent tariff. Output tokens generally cost several times more than input tokens. Cached reads generally cost a small fraction of fresh input. Batch work generally cuts bills roughly in half in exchange for waiting. Those ratios have survived generation after generation of models even as the exact numbers move downwards.

Now put your phone in your pocket, and let us begin with how to choose, pay for and combine modern models without guessing.