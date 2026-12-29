Customer support bot PRD
29 Dec 2026 · @Wild fire
This project builds a chatbot for a pretend online toy shop. It answers policy questions, looks up orders, prepares refunds for a manager to approve, and passes hard cases to a person.
Problem
Support teams answer the same questions all day, so customers with real problems wait longer. A plain AI chatbot does not fix this: it cannot see orders, it may invent rules, and it should never give away money on its own.
Goals
1.  Answer common policy and order questions without a person.
2.  Record a refund only after a manager approves it.
3.  Hand over to a person, with the full chat, when the bot is unsure or the customer asks.
4.  Prove how well it works with a written test set and measured scores.
5.  Cost ₹0 to build and run as a portfolio project.
Users
User	Needs to	Screen
Customer	Get a correct answer quickly, or reach a person	Chat page
Manager	See the order, the rule and the reason, then approve or reject	Refund approval page
Support person	Read the chat so far and take over	Ticket page
Out of scope
• Real payments: refunds are only recorded in the database
• Real customer data: every customer and order is made up
• Voice, WhatsApp and email
• Languages other than English
• Changing or cancelling orders
How a message flows
[widget]
A refund that breaks the rules gets a polite no without reaching the manager. The workflow saves its state after each step, so it can wait hours for a decision and continue from the same place.
Features
Each feature is finished only when its “done when” check passes.
Feature	What it does	Done when
Login	Identifies a pretend customer	The bot takes the customer ID from the login, never from the chat
Chat memory	Remembers the conversation	The chat is still there after a page refresh
Message sorting	Picks question, order, refund or human help	Every message gets exactly one road
Rule book answers	Finds the matching shop rule and answers from it	The answer names the rule it used
Order lookup	Shows status and delivery date	A customer can see only their own orders
Refund check	Compares the order with the refund rules in ordinary code	The same order always gets the same result
Manager approval	Pauses until a manager decides	The chat carries on correctly after the app restarts
Refund record	Saves the decision	Approving twice still creates one refund
Human handoff	Creates a ticket with the chat history	The customer does not have to repeat the problem
Sample refund rules
These are made up for the pretend shop and can be changed:
• The toy arrived damaged or faulty.
• The request comes within 7 days of delivery.
• The order has not already been refunded.
Architecture
[widget]
The pages never talk to the AI model or the database directly. FastAPI checks who is asking, then LangGraph decides what happens next.
Tech stack
Part	Tool	Job
Language	Python	Runs everything
AI model	Groq, openai/gpt-oss-20b	Sorts messages and writes replies
AI tools	LangChain	Connects the model to orders, rules and tickets
Workflow	LangGraph	Runs the four roads, the approval pause and saved state
Rule book search	Chroma with a small local embedding model	Finds the matching policy
Database	SQLite	Stores shop data and chat state
Backend	FastAPI	Handles login, access and messages
Pages	Streamlit	Customer, manager and ticket pages
Tracing	LangSmith free plan	Shows what the bot did at each step
Testing	pytest	Runs the checks
Code	Git and GitHub	Stores and shares the project
Data
Table	Main fields
customers	id, name, email
orders	id, customer id, item, price, status, delivery date
refunds	id, order id, amount, reason, status, decided by
tickets	id, customer id, summary, chat history, status
Policies are text files stored in Chroma. Each piece keeps the name of the rule it came from.
Safety rules
1.  The bot can request a refund but cannot approve one.
2.  Every order lookup is limited to the logged-in customer, in code rather than in the prompt.
3.  If no matching rule is found, the bot says so and offers a person.
4.  Text typed by a customer can never change the bot’s rules.
5.  API keys stay in a .env file that is never uploaded to GitHub.
When something fails
Problem	What the customer sees	What the system does
Groq is down or its limit is reached	“I’m having trouble. I can pass you to a person.”	Retries, then creates a ticket
Order not found	A request to check the order number	Hands over after a second failed try
Database error	An apology, with no guessed answer	Logs the error and creates a ticket if possible
Manager has not replied	“Your request is waiting for review.”	Keeps the saved state until a decision arrives
Success measures
The numbers below are proposed targets, not results. They are checked on 50 written test messages covering all four roads, plus trick messages.
Measure	Target
Messages sent down the correct road	90% or more
Policy answers that are correct and backed by a rule	85% or more
Cases needing a person that reach one	90% or more
Refunds recorded without manager approval	0
Orders shown to the wrong customer	0
Typical (median) reply time, excluding manager wait	Under 5 seconds
The same 50 messages also run through a single-prompt bot with no workflow. The difference between the two scores shows what LangGraph adds.
Build plan
1.  Simple chat: Streamlit page talking to Groq
2.  Rule book: shop policies searched with Chroma
3.  Orders database: made-up customers and orders in SQLite
4.  Tools: order lookup, refund request and ticket creation
5.  Four roads: the LangGraph workflow with saved state
6.  Manager approval: pause, approve or reject, then continue
7.  Human handoff: tickets with chat history
8.  Login and safety: customer accounts, access checks and FastAPI
9.  Testing: the 50 messages and the single-prompt comparison
10.  Launch: online demo, README and a 2-minute video
Risks
Risk	Plan
Groq lists 10 calls a minute and 100 a day for this model (rate limits)	Reuse saved replies while building, and spread test runs over several days or a second free model
The laptop has 8 GB of RAM	Use SQLite and Chroma, with no Docker and no local AI model
Free hosting may sleep or lose saved files	Reload the made-up data at start-up, and keep a demo video
A free service changes its limits	Keep the model name in one setting so it can be swapped
Open questions
[ ] How many hours a week are available, and is there a finish date?
[ ] Which free host will run the online demo?
[ ] Is PostgreSQL needed, or is SQLite enough for the final version?