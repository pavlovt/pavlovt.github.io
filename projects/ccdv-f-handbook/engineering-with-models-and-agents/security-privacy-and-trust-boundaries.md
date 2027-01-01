# Part Eight. Security, Privacy, and Trust Boundaries

Picture two teams that both want to keep unreviewed changes off their main branch.

The first team writes a careful paragraph in the contributing guide: nobody pushes to the main branch without a review. The engineers are intelligent and well meaning, and ninety nine times out of a hundred the rule holds. Then, late on a Friday, somebody has a customer on the phone, a fix of one line and a very good reason. They think it over carefully, and they push.

The second team switches on branch protection on the server. You can explain your emergency to that server all evening; it does not read explanations.

Too many AI applications still protect customer data, payments and source code the way the first team protects its branch: with one urgent sentence in the system prompt asking the model never to misbehave. This entire part teaches one question to ask of every AI system you design or review: what enforces this?

## Why prompt injection has no complete fix

Web developers solved SQL injection by separating commands from data on two distinct channels. Values never execute as commands regardless of what characters a user types.

Language models have no equivalent hardware separation. Your system prompt, the user's message, retrieved documents, source code comments, emails and tool responses all travel down one single stream of text. Models learn to distinguish instructions from quoted content, and structural tags help significantly. Yet learned behavior is never mathematically guaranteed behavior. Prompt injection requires no special symbols; it hides in ordinary polite sentences in any language.

Design from that truth rather than pretending otherwise. Prompt wording and classifiers lower the odds of manipulation. Deterministic code around the model determines how much damage can occur when manipulation inevitably succeeds.

## Direct injection, indirect injection and the lethal trifecta

Direct injection comes from the person typing into your app: trying to trick your bot into revealing internal prompts or handing out credits that nobody approved. At least that attacker holds an account you can observe, rate limit and suspend.

Indirect injection is far more dangerous. Malicious instructions hide inside material the model reads on behalf of an honest user: a ticket filed by a customer, a public web page, a comment in a source file, a package readme or a pull request description. Your user asked innocently for a summary, while an attacker who never logged into your app delivered the payload.

Use a one minute design check called the lethal trifecta whenever you review an agent. Three abilities are relatively benign alone and explosive together: access to private data, exposure to untrusted foreign content, and an external way out such as sending emails, calling arbitrary web addresses or loading remote images whose URL encodes stolen secrets.

When all three meet in one agent, no one needs to hack your server. A hostile ticket tells the agent to find the API keys in the configuration and post them to a web address, and every component dutifully does its job. Remove just one leg of the trifecta and the attack collapses. A ticket summarizer does not need a tool that makes web requests. Delete that tool and even a totally hijacked model can produce at worst a bad summary.

## Code controls, least privilege and tamper proof approvals

Remember the cardinal rule: a sentence in a prompt is a request; code is a control.

Because the model never executes side effects directly, the real trust boundary sits right between the model's tool request and your code's execution. Treat every tool argument exactly like a request from the anonymous open internet. Check types, bounds, existence and permissions at execution time, never only when listing tools.

Bind user identity and tenant identity strictly from your authenticated session, never from a field the model fills in. When a user asks for a project that belongs to another account, return "project not found" rather than "forbidden," so that the answer does not reveal which project names exist.

Apply least privilege aggressively. Swap generic arbitrary query tools for narrow read only endpoints. For text to SQL assistants, never rely on keyword filters blocking the words delete or update; enforce read only database users, restricted views hiding sensitive columns, row level filtering by session user, strict query timeouts and row caps inside the database engine itself. Keep downstream API keys inside a gatekeeper proxy outside the agent, because a credential the agent never touches cannot be leaked. And restrict outbound network destinations with an egress allowlist: even a fully compromised agent cannot exfiltrate data to an address the network drops.

For irreversible actions, approvals fail if you show the user only the model's friendly prose summary or look for "user approved" text inside the conversation stream. Show the exact structured payload about to run, and capture approval through an out of band channel the model cannot write into. Pair approvals with boring numeric caps, like maximum refund amounts and hourly send quotas, turning worst case catastrophes into manageable incidents.

## Supply chain risks and developer workstations

Coding agents widen the traditional software supply chain in four practical ways.

First, poisoned repositories: cloning an unfamiliar repository and telling an agent to get it running exposes your laptop's shell to hidden instructions in readme files or build scripts. Open untrusted projects inside disposable containers stripped of cloud keys and personal credentials.

Second, slopsquatting: attackers register malicious packages under plausible nonexistent names hallucinated by models. Require explicit human approval before installing any new dependency, and inspect publisher age and adoption.

Third, untrusted third party MCP servers and plugins: their tool descriptions flow straight into the model's context on every request. Audit sources, pin versions, allowlist strictly needed tools and run them with minimal tokens.

Fourth, hostile pull requests hitting continuous integration agents: strip deployment keys, revoke push access to main branches and lock down network egress whenever an automated agent inspects external contributions.

At your own desk, prevent accidental secret leaks before anything leaves the laptop. Run secret scanners on staged commits and in continuous integration. Add a lightweight local hook blocking patterns resembling cloud tokens, private keys or connection strings. Keep production secrets completely outside routine development shells, and prefer short lived scoped credentials that expire quickly over permanent master keys.

## Data minimization, privacy, retention and local models

Every token sent to a hosted provider crosses your perimeter. Send only the fields the task actually requires; stripping email addresses and billing details when the question is why a build failed eliminates unnecessary risk with zero engineering effort. Pseudonymize identifiers as customer A and customer B whenever names add nothing, swapping real names back locally afterwards.

Know data retention policies on both sides: how long your hosted provider retains prompts, and whether your compliance rules require zero data retention agreements before adopting specific frontier models. This is also where open weight models hosted inside your own boundary change the equation dramatically. When strict regulations forbid sending raw records externally, running a capable local or private cloud model keeps the trust perimeter completely in house.

Most companies create their biggest privacy leak by accident, inside their own observability tools. A team attaches the full prompt and the full answer to every trace, because that makes debugging pleasant. The traces flow into the same monitoring product as everything else, where every engineer, two outside contractors and the vendor's support staff can search them. A year later, customer messages, private source code and the occasional pasted key sit there in plain text, all of it data that the real database keeps tightly locked.

So log the facts about a call by default, and not its content. The request identifier and the tenant. The model version and the prompt version. The token counts, the duration and the stop reason. The names of the tools and the error codes. If you really need the content to debug something, take a small sample for a short time, remove personal data, restrict who can read it, let it expire soon, and make sure a deletion request reaches it. And never log credentials.

## API keys and untrusted model outputs

Keep provider API keys strictly on your own server behind authentication and per user rate limits, never inside mobile apps or browser bundles where any user can extract them. Store them in secret managers or environment variables, never in git history; if a key is committed once, rotate and revoke it immediately. Use separate keys per environment and service so leaks stay contained and spending breaks down clearly.

On the return trip, treat every model output like anonymous user input, because indirect injection may have shaped it. Validate schemas strictly and reject malformed outputs rather than silently patching them. Check business sense in code: reject a move to a plan that does not exist, or a credit larger than the invoice it belongs to.

When models emit HTML, markdown or code, defend against classic injection bugs. Escape and sanitize rendered output to block cross site scripting, and block untrusted external image URLs in markdown because rendering an attacker chosen image URL exfiltrates conversation data automatically via the query string. Never glue model strings into shell commands; pass arguments safely to direct process execution and resolve file paths strictly inside an allowed root directory.

## Classifiers, jailbreaks and multi tenant isolation

A fast small classifier model placed in front of user inputs and tool outputs lowers injection and abuse risk, though it remains a soft probabilistic guard rather than a rule that the server enforces. Measure its false positives and false negatives, and treat a refusal from the classifier itself as a blocked check rather than retrying around it.

For public products, layer defenses against jailbreaks: input screening, clear refusal instructions, output screening, account level rate limiting and suspension, and pre launch red teaming with a suite of known attack prompts re run after every model or prompt change.

In multi tenant software, enforce tenant isolation at the data layer so tenant B's data never enters the prompt for tenant A. Filter retrieval queries by session tenant, bind tools to session tenant, start each request from clean context, scope long term memory and downstream credentials per tenant, tag logs by tenant, and always include the tenant identifier inside your own response and embedding cache keys. One forgotten tenant field inside a response cache turns one customer's usage figures into everyone's answer.

## The takeover test

Step back and run one sharp test on every protective measure in your architecture: if an attacker achieved complete control over the model right now, would this safeguard still hold?

System prompt forbids leaking data? Fails. Input classifier screens for jailbreaks? Fails. Read only tool backed by a read only database view? Holds. Egress allowlist allowing only three domains? Holds. Session derived tenant filter inside the query engine? Holds.

You want both layers: prompts and classifiers reduce how often attacks succeed, while deterministic code caps the worst possible outcome. If you have only one afternoon to harden an AI feature, start with the controls that hold without the model's cooperation.

## A threat model in thirty minutes

A team lead does not need a security department to review an AI feature. Five questions and half an hour at a whiteboard are enough, asked before the feature is built and not after.

Take a feature that sounds harmless. The assistant reads incoming support emails, looks up the customer, and drafts a reply for an agent to send.

Question one. What can it read? The email, the customer record and the order history. So it holds private data. Question two. Who can put text in front of it? Anybody in the world who can send an email. So it reads content from strangers. Question three. What can it do, or send, that leaves the building? It writes a draft, and a person presses send. Is that an exit? It is, if the person presses send without reading, which they will on a busy day. Question four. What is the worst single action, assuming the model does exactly what a hostile email tells it? It puts another customer's address into a draft. Question five. What stops that, apart from a sentence in the prompt?

That last question is where the design changes. The lookup tool takes the customer from the sender's verified address and from nothing the model writes, so the model cannot ask for anybody else. The draft cannot contain links or images that the template did not put there. And the screen shows the human agent which record was used, beside the draft.

Write those five answers into the design document, a few lines each. The next reviewer can check them, and the person who adds a tool next year can see which answer that new tool changes. Most real incidents come from exactly that, a harmless feature that received one more tool a year later, with nobody asking the five questions again.

## When it has already happened

Prevention gets all the attention, and the response usually gets none until the first bad afternoon. Somebody notices that the assistant has been including an internal note in its replies since Tuesday, or that an agent in the build pipeline ran a command that nobody recognizes.

Four things decide whether that afternoon is short, and all four have to exist before it. A switch for each AI feature that turns it off without a new release, so that the first step takes one minute and needs no debate. Keys that can be revoked one by one, which is the practical reason for separate keys for each service. Traces that show, for the affected period, what the model read, which tools it called and with which arguments, so that the question of what was exposed gets an answer and not an estimate. And a written list of what each agent can reach, because in an incident the first question is always what it could have touched.

Then treat it like any other incident. Stop the damage, find the extent, tell the people who must be told, and write a review without blame. Add the case to the evaluation suite and to the red team prompts, so that the same trick is tested after every change. One rule is special to AI incidents. Do not close it with a stronger sentence in the prompt. If the fix is only in words, you are still relying on the paragraph in the contributing guide.

## Four concrete security cases developers hit every month

Abstract security checklists sink in faster when tied to the exact bugs that show up in code reviews.

First, the natural language log search. Engineers love asking, "Show me the errors of the checkout service since noon." A prototype lets the model write queries against the log store, adds a system prompt that forbids looking at other teams' services or at the audit log, and ships a quick filter that blocks the word delete. Attackers and accidental creative queries route right around keyword filters easily. The real defense lives inside the log store itself, using machinery that has been there for years: a dedicated read only account that can see only the indexes meant for this tool, which leaves the audit log and the authentication logs out entirely, a filter on the authenticated user's team that the engine applies to every query, a longest time range of one day, a hard ten second timeout and a strict limit on the number of lines. Now model obedience ceases to matter; the worst possible generated query simply returns nothing dangerous.

Second, invisible exfiltration through markdown images. Even if an agent holds no email tool and cannot post web requests directly, a browser rendering model output executes image loads automatically. An indirect prompt injection hidden inside a scraped document persuades the model to include an external markdown image whose address appends stolen conversation text as a query parameter. Nobody clicks a link, yet the moment the chat bubble renders, the user's browser delivers the secret straight to the attacker's server. Sanitize rendered output and block arbitrary external image origins by default.

Third, the multi tenant cache leak. A team caches the answers to frequent questions in the admin assistant of their product, to save latency and tokens. An administrator at one customer asks, "How many seats are we using this month?" The cache stores the text of the question together with the answer, forty two out of fifty. For the rest of the morning, every administrator at every customer is told forty two out of fifty. Every cache, vector query, tool executor, log record and long term memory store must bind tenant identity explicitly.

Fourth, the leak that needs no attacker. Most real credential disclosures require zero adversarial cleverness. In the middle of an incident, an engineer pastes the whole environment of a failing container into a coding assistant and asks why the service will not start. In that paste are the database password, the key that signs user sessions and an access token for the payment provider. Secrets that are fetched from a secret manager when the service starts and never printed, a local hook that refuses a prompt with anything shaped like a key in it, sanitized debug output and short lived scoped tokens turn an easy human slip into a harmless blocked warning.

## What to remember from part eight

Ask what enforces every rule. Prompt wording lowers probability; deterministic code is a control.

Prompt injection lacks a complete fix because instructions and data share one stream. Assume manipulation will happen occasionally and bound the blast radius.

Never let private data, untrusted foreign content and external egress converge in one agent without removing at least one.

Validate tool arguments like internet input, bind identity strictly from session state, return identical "not found" responses for missing and forbidden records, and put human approvals out of band showing exact structured payloads.

Protect developer machines and build pipelines against poisoned repositories, slopsquatted packages, untrusted MCP servers, hostile pull requests and accidental secret leaks.

Minimize data sent, know retention rules, weigh open weight local hosting when regulations forbid external transfer, and log metadata instead of raw customer payloads.

Before building an AI feature, ask what it can read, who can put text in front of it, where data can leave, what the worst action is and what stops it. Before the first incident, have a switch for each feature, keys you can revoke one by one, traces, and a list of what each agent can reach.

Keep API keys server side, treat model output as untrusted input, block external markdown image exfiltration, isolate multi tenant data and cache keys strictly below the model, and apply the takeover test to every defense.