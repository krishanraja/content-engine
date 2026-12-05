# Off-day research, week of 14 December 2026

Researched Saturday 5 December 2026 by a separate reader. Window: 21 November to 5 December 2026.
Every quote is copied from the saved page text in `research/pages/off-*.txt`. WebFetch returns extracts,
not whole pages, so each saved file holds the exact sentences the tool returned, with its URL and date.

Limits of this run:
- The shared web-search budget ran out part way through. Fewer funny-story leads could be checked than planned.
- theguardian.com, theverge.com and bbc.co.uk cannot be fetched by this tool. Where they are the primary report,
  the story rests on outlets that quote them, and that is said against each item.
- Three of the four shorts are about Meta's Muse agent. Variety is thin; see the note at the end.

## A. Utility carousels

### 1. adobe-ai-shoppers (business)
- Thing: Adobe Analytics' Cyber Monday 2026 numbers on shoppers arriving from AI tools.
- What it does: tells a retailer how shoppers who click through from ChatGPT-style tools behave.
- Number: AI traffic to US retail sites up 91% on the year; it converted 72% better and made 103% more revenue per visit; Cyber Monday spend $15.6 billion.
- Catch: Adobe counts only shoppers who click a link from an AI tool; growth is slowing from last year's 670%.
- How to try: in your own analytics, tag referrals from chatgpt.com, gemini.google.com, perplexity.ai and similar, and compare their conversion with the rest.
- Source: Adobe newsroom, 1 Dec 2026, https://news.adobe.com/news/2026/12/us-cyber-monday-hits-record
  Quote: "On Cyber Monday, AI traffic converted 72% better (visits that result in purchases) than non-AI traffic."
- Other: Fox Business, 1 Dec 2026: "AI traffic generated 103% more revenue per visit than non-AI traffic..."

### 2. salesforce-agent-shoppers (business)
- Thing: Salesforce's Cyber Week 2026 results on shopping agents on retailers' own sites.
- Number: $352.4 billion global online sales; AI and agents influenced $77.5 billion; brands with agents grew sales 69% faster; shoppers who used a brand's agent spent 54% more.
- Catch: Salesforce's own data, blending first- and third-party figures and assumptions; correlation, not proof that agents caused the growth.
- How to try: put a shopping assistant on your own site (most commerce platforms offer one) and track spend per order for those who use it.
- Source: Salesforce newsroom, 3 Dec 2026, https://www.salesforce.com/news/press-releases/2026/12/03/cyber-week-results-2026/ (read at https://www.salesforce.com/news/?p=97369)
  Quote: "shoppers who interacted with a brand’s agent spent 54% more during Cyber Week."

### 3. shopify-ai-channels (business)
- Thing: Shopify's Black Friday Cyber Monday 2026 data.
- Number: $18.1 billion sales, up 24%; AI-driven traffic to storefronts up 5.8x; orders from AI channels up 6.6x; new buyers from AI channels at nearly 2x the rate of other channels.
- Catch: Shopify does not say what share of orders came from AI channels, so the growth is from an unknown base.
- How to try: check that your product pages carry clear titles, prices and stock, which AI shopping tools read.
- Source: Shopify, 1 Dec 2026, https://www.shopify.com/news/bfcm-data-2026
  Quote: "New buyer orders from AI channels occurred at nearly 2x the rate of other online channels"

### 4. gmail-ai-inbox (both)
- Thing: AI Inbox in Gmail, now on Google Workspace Business Starter, Standard and Plus.
- What it does: a left-panel view of suggested to-dos and topics to catch up on.
- Price: Business Starter lists at $7.00 per user per month; the pricing page shows 50% off for 3 months and a 14-day free trial.
- Catch: US only and English only at launch.
- How to try: open Gmail on a Workspace business account and look for AI Inbox in the left panel.
- Source: Google Workspace blog, 2 Dec 2026, https://workspace.google.com/blog/product-announcements/december-workspace-drops-ai-inbox-in-gmail-longer-sharper-videos-in-vids-one-prompt-deck-editing-in-slides-and-more
  Quote: "AI Inbox in Gmail is now available to Google Workspace Plus, Standard, and Starter business plans..."
- Price page: https://workspace.google.com/pricing ("Price is per user/month and does not include tax"; "Try Google Workspace for 14 days").

### 5. google-vids-clips (creator)
- Thing: Google Vids AI video clips, plus whole-deck edits in Slides, from the same December drop.
- What it does: generates clips up to 15 seconds with better speaking realism; Gemini in Slides edits one slide or the whole deck from one prompt.
- Price: anyone with a Google account gets up to three clips a month free.
- Catch: three a month; more needs the AI Expanded Access add-on.
- How to try: vids.google.com with any Google account.
- Source: same Google post, 2 Dec 2026.
  Quote: "Vids now generates AI video clips up to 15 seconds with greater speaking realism and improved image reference quality."

### 6. meet-live-translate (both, teams)
- Thing: Gemini 4 Live Translate in Google Meet and the Translate app.
- What it does: near-real-time spoken translation in calls; Google says it cuts the start-up wait nearly in half, across 70+ languages.
- Catch: in Meet it starts with eligible Google AI subscribers; Workspace work accounts are "coming soon".
- How to try: the Google Translate app on Android or iOS, with any headphones, today.
- Source: Google blog, 2 Dec 2026, https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-live-gemini-4-live-translate/
  Quote: "Gemini 4 Live Translate cuts initial translation latency nearly in half."
- Other: Digital Trends, 3 Dec 2026: "eligible Google Workspace customers on work accounts expected to get it soon."

### 7. chatgpt-dots-plus (both)
- Thing: OpenAI's Dots agent, now on ChatGPT Plus worldwide, including the UK and EEA.
- What it does: a standing assistant with its own cloud computer that keeps working between chats (for example spotting a bill increase and finding a better deal); an activity view shows and stops tasks.
- Price: Plus is $20 a month (Let's Data Science; the pricing page did not render prices).
- Catch: gradual roll-out; usage is "temporarily extended" and counts toward the plan allowance; meeting help is still "working on"; Wallet is US only.
- How to try: ChatGPT on the web on a Plus plan (dots cannot be created on mobile, per help-centre snippets).
- Source: OpenAI, 2 Dec 2026, https://openai.com/index/bringing-dots-to-more-people-in-chatgpt/
  Quote: "Dots are now available globally on Plus, Pro, Business Standard, and Business Premium plans"
- Others: TechCrunch, 2 Dec 2026 (Ivan Mehta); Let's Data Science, 2 Dec 2026: "OpenAI announced on December 2 that its Dots AI agents are rolling out on the $20-per-month ChatGPT Plus plan."

### 8. claude-team-projects (both, teams)
- Thing: the new Claude projects for Team and Enterprise.
- What it does: you say what needs doing in one conversation and Claude starts a thread for each piece, run in parallel.
- Catch: turns on by default for eligible Team organisations unless an owner presses "Keep disabled"; shared projects and some with scheduled tasks or local folders cannot be upgraded. Date conflict: the help article says 17 December; the 30 November release-notes entry (seen only in search summaries) says 9 December. Check before publishing.
- How to try: Organization settings, Projects.
- Source: Claude Help Center, https://support.claude.com/en/articles/18672918 ("Updated this week"; release-notes entry 30 Nov 2026)
  Quote: "users say what needs to be done in one conversation, and Claude starts a thread for each piece."

### Reserve: aws-quick-docs (business)
- AWS Quick adds AI-native Docs (preview from December), Sheets and Slides (preview January 2027). No price published.
- Source: About Amazon, 30 Nov 2026, https://www.aboutamazon.com/news/aws/aws-quick-ai-for-work
  Quote: "Quick Docs will be available in preview for customers starting in December."

## B. Funny true shorts

### 1. muse-restaurants-phone
- What happened: days after Meta launched its Muse agent in the UK, restaurants were fielding calls, emails and app bookings from bots. Dave Strauss of Bouchon Racine argued with a caller that sounded human, told it never to call again, and said he would drop online booking if he could. Jeremy King of Simpson's in the Strand said restaurants are turning more analogue.
- Why funny: the newest AI on earth is pushing London's best restaurants back to the landline.
- Primary: The Guardian, 28 Nov 2026 (not fetchable). Read via Digital Trends, 28 Nov 2026:
  "Strauss argued with it, told it never to call again, and said he would ditch online booking if he could."
- Other: Let's Data Science, 28 Nov 2026: "Jeremy King, who owns Simpson's in the Strand, said the depersonalizing push of AI is steering his restaurants toward a more analogue approach."

### 2. muse-walmart-16-minutes
- What happened: The Verge's Mia Sato let Muse do her Black Friday shopping. It spent 16 minutes trying to check out at Walmart, kept asking her for codes she had to type herself, then said Walmart would not take Apple orders through it. When she ordered the AirPods by hand, Walmart cancelled her orders for exceeding quantity limits.
- Why funny: the agent built to save her time made her do every step, then got her flagged for doing them.
- Primary: The Verge, 3 Dec 2026 (not fetchable), text read via AI Chief repost:
  "I then watched Muse navigate Walmart's site for 16 agonizing minutes as it tried to check out."
- Other: AI News Weekly, 3 Dec 2026: "Meta's Muse shopping agent spent 16 minutes trying to check out a single gift on Walmart during Black Friday, then failed."

### 3. muse-shop-it-yourself
- What happened: a Muse user's AutoZone order was cancelled 17 hours later with an unspecified error; Muse then advised her to buy it on Amazon herself, and had earlier suggested a 75%-off product from an unreviewed shop called Crazy Hobby Supply.
- Why funny: the shopping agent's best advice was to do the shopping yourself, at a shop that blocks it.
- Primary: CNBC, 27 Nov 2026, https://www.cnbc.com/2026/11/27/ai-shopping-agents-retailer-blocks.html
  "Honestly, the most reliable path now is you ordering on Amazon yourself,"
- Other: The New York Times via The Star, 2 Dec 2026: "Amazon blocked Muse after its release in September, as have banks like JPMorgan Chase." (confirms the Amazon block; the AutoZone anecdote itself is single-sourced)

### 4. agents-20-million
- What happened: after a year of agent hype, Stripe's figures showed agents using its Link wallet spent about $20 million from Black Friday to Cyber Monday, while Adobe counted $48.6 billion spent online in the same stretch.
- Why funny: the year's most hyped shopper spent about four cents in every hundred dollars. (Check: $20m of $48.6bn is about 0.04%.)
- Primary: The New York Times via The Star, 2 Dec 2026, https://thestar.com.my/tech/tech-news/2026/12/02/who-let-ai-agents-buy-things-over-black-friday-hardly-anyone
  "a negligible amount over the busiest shopping week of the year."
- Other: The Verge via AI Chief, 3 Dec 2026: "orders from agents using Link, a digital wallet developed by Stripe, spent just $20 million between Friday and Monday"

Rejected: McDonald's Blackburn AI mural ("Crampions", Liverpool's cathedral labelled Blackburn's) is very funny but dated 14 to 16 Nov, outside the window. Nuance Labs' "Emma" avatar glitch (NBC, 5 Dec) had no second readable outlet. Visa's shopping-agent benchmark is 5 Nov. A chatbot-loop story (Doctorow, 5 Dec) is about a law.

Variety note: shorts 2, 3 and 4 are all agent shopping. Shorts 3 and 4 could merge into one, which leaves a gap for one more non-Muse story once search is available again.
