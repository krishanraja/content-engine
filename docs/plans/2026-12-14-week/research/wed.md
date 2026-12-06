# Wednesday under.the.hood: research, 5 December 2026

Separate reader. Every quote below is copied from the saved pages in `research/pages/wed-*.txt`. Note on method: WebFetch returns extracted passages, not raw HTML, so each saved page is the text the tool returned for that URL; quoted lines are verbatim from the page as returned.

Confirmed: 1 (Rust), 2 (Sierra, vendor claim), 3 (Gemini 4 Live, without the price claim), 4 (Qwen 4 35B-A3B, without the "beats 125B" claim), 6 (Amazon Ergo and Trainium3SR), 8 (RTX 3050).
Dropped: 5 (HBR, key numbers not found anywhere), 7 (no dated story in window), Clay (only OpenAI's page). No extra stories found that met the bar.

## 1. Anthropic moves the Claude API from Python to Rust (confirmed)

- What happened: Anthropic rewrote the Messages API, the front door every Claude customer uses, from Python to Rust, and Claude wrote the first version of the core request path in about a week. The hard and long part was proving the new one behaved exactly like the old one on live traffic.
- Date: 25 November 2026.
- How it works: they ran the model once, fed the same answer to old and new code side by side, and had Claude agents chase every difference until they matched.
- Key number: about 70% less CPU per request, more than 80% less memory, about 20% faster to first word.
- Sources:
  - Primary, Anthropic, 25 Nov 2026, https://www.anthropic.com/research/migrating-api-to-rust : "Verification, not generation, had become the bottleneck." Also: "Claude wrote a first version of the API’s core request path in about a week."
  - InfoWorld (Taryn Plumb), 25 Nov 2026, https://infoworld.com/article/4253460/anthropic-says-it-moved-its-claude-api-from-python-to-rust-with-no-downtime.html : "When Anthropic decided to port its Messages API from Python to Rust, Claude wrote the code in about a week."
  - Let's Data Science, 25 Nov 2026, https://letsdatascience.com/news/anthropic-migrates-messages-api-to-rust-using-claude-agents-17458b62 : "The Rust API passed about 98% of its tests in April" yet "only about a quarter of inputs matched Python on production traffic."
- Not confirmed: "spent longer checking it than writing it" is the gist, not a stated duration; no source gives the checking period in weeks.

## 2. Sierra: three months of work in two days with Codex (confirmed as a vendor claim)

- What happened: Sierra engineer Allen Chen rebuilt the permissions system of Pinecone, Sierra's internal AI platform, in two days using OpenAI's Codex; he estimated it would otherwise have taken at least a quarter. Codex planned the work, then split it across sub-agents that wrote more than a hundred pull requests in parallel.
- Date: 4 December 2026.
- How it works: one engineer approves a plan; Codex hands pieces to several helper agents at once and checks the changes in a browser.
- Key number: at least a quarter of work done in two days; 80 permissions, over 100 pull requests.
- Sources:
  - Primary, OpenAI customer story, 4 Dec 2026, https://openai.com/business/customer-stories/sierra-internal-ai-codex : "Once he approved the plan, Codex delegated work to sub-agents that produced the pull requests in parallel."
  - Pivot News (James Okafor), 5 Dec 2026, https://pivotnews.ai/five/sierra-rebuilds-access-controls-for-internal-ai-platform : "The 2-day and 3-month figures are Chen's own estimates, and no outside party has verified them."
  - Equal Experts AI Wiki, 4 Dec 2026, https://aiwiki.equalexperts.ai/entries/sierra-completes-3-months-of-work-in-2-days-with-codex : "Using the prebuilt agents' harness, Sierra shipped a major platform upgrade within a week."
  - Background, Sierra's own blog, 15 Jul 2026 (outside window), https://sierra.ai/blog/pinecone-harnessing-the-wisdom-of-the-workforce : "96% of engineering now uses Pinecone."
- Caveat: both other outlets relay OpenAI's account; no independent reporting. Weak corroboration. Clay (OpenAI story, 24 Nov 2026) was not fetched beyond search; single source, dropped.

## 3. Google Gemini 4 Live and Live Translate (confirmed on speed; price claim NOT confirmed)

- What happened: Google released Gemini 4 Live, a voice model that starts answering in 0.39 seconds, and Gemini 4 Live Translate, which starts speaking a translation in under two seconds across more than 70 languages. It can keep talking while it runs a task in the background.
- Date: 2 December 2026.
- How it works: the model listens to raw audio and speaks back directly, acknowledging the caller at once while the tool work runs in parallel.
- Key number: 0.39 seconds to first audio, over 3x faster than Gemini 3.8 Live.
- Sources:
  - Primary, Google blog (Bo Li, Evan Crew), 2 Dec 2026, https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-live-gemini-4-live-translate/ : "Cuts time to first audio by over 3x compared to Gemini 3.8 Live."
  - PPC Land (Luís Rijo), 3 Dec 2026, https://ppc.land/googles-gemini-4-live-cuts-spoken-reply-delay-to-0-39-seconds/ : "Gemini 4 Live acknowledges the speaker straight away, keeps the conversation going and runs the work in parallel,"
  - Let's Data Science, 2 Dec 2026, https://letsdatascience.com/news/google-launches-gemini-4-live-and-live-translate-voice-model-f61cde65 : "Initial latency falls to 0.39 seconds, from over a second in the previous generation."
- Not confirmed: the "undercut ElevenLabs and OpenAI by about 3x" price claim. Google's post names neither company and gives no price; it appears only on aiweekly.co (search snippet, not read). The VentureBeat lead URL returned 404. PPC Land reports Live Translate at $3.50 / $21.00 per million tokens (about $0.037 a minute) and no published Gemini 4 Live price.

## 4. Qwen4-35B-A3B, Alibaba's first open-weight Qwen 4 model (confirmed; "beats 125B" NOT confirmed)

- What happened: Alibaba's Qwen team released Qwen4-35B-A3B as free open weights, the first downloadable Qwen 4 model after the API-only Qwen4-Max. It has 35 billion parameters but uses only about 3 billion for each word it writes.
- Date: 4 December 2026.
- How it works: a "mixture of experts": the model is split into many small specialists and only the few relevant ones switch on for each word, so it runs on far less hardware.
- Key number: 35B total, 3B active; 1,048,576-token context.
- Sources:
  - Primary, Hugging Face model card, Dec 2026, https://huggingface.co/Qwen/Qwen4-35B-A3B : "Number of Parameters: 35B with 3B activated, plus 20B n-gram embedding and 2B MTP"
  - The Standard (Hong Kong), 4 Dec 2026, https://www.thestandard.com.hk/innovation/article/350498/Alibabas-Qwen-releasesQwen4-35B-A3B : "matching the hundred-billion-parameter Qwen3.8-Flash in certain capabilities."
  - Ultrathink, 5 Dec 2026, https://ultrathink.ai/news/qwen4-35b-a3b-open-weights : "Context length on the card is 1,048,576 tokens, native."
- Not confirmed: that it beats a larger 125B model (The Standard says only "matching ... in certain capabilities"; a search snippet from another site shows it scoring below Qwen3.8-Flash-Next on GPQA). "On-device" is overstated: the card says "local, self-hosted deployment", not phones. The Qwen blog "Welcome Qwen 4" was not found.

## 5. HBR: organising work around agents (DROPPED)

- The article exists (hbr.org, 3 Dec 2026, Johnston, Holtz, Chatterji and others; based on Codex usage data). Visible text: "the benefits remain concentrated among early adopters."
- The Virgin Atlantic pods and the "shared understanding fell from 67% to 25% in two weeks" figures could not be found on the visible HBR page or any other outlet. Full text is paywalled. Do not use the numbers.

## 6. Amazon Ergo and the Trainium3SR chip (confirmed)

- What happened: Amazon released Ergo, a free open-weight model for coding and agent work, priced on Bedrock at $1 per million input tokens and $3 per million output. Alongside it Amazon showed Trainium3SR, a chip pairing that splits answering into two jobs so Ergo can write far faster.
- Date: 1 December 2026.
- How it works: one chip reads the question; a second chip, with its memory built into the chip itself, writes the answer word by word, removing the wait for memory.
- Key number: 1.1 trillion parameters, about 55 billion active per word; 400 tokens a second standard, up to 2,200 in limited-preview Turbo; $1.41 per coding task on Amazon's own test.
- Sources:
  - Primary, Amazon, 1 Dec 2026, https://www.aboutamazon.com/amazon-ergo : "On AI SWE, it averages 14.3 minutes and $1.41 per task: 50% faster than Kimi K3.1 Pro, at about 10% lower cost."
  - Primary, Amazon, 1 Dec 2026, https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip : "Trainium3 handles prefill, and the new chip takes over the decode step, speeding up token generation significantly."
  - The Next Web (Ana Maria Constantin), 2 Dec 2026, https://thenextweb.com/news/amazon-ergo-open-weight-model-trainium : "Co-developing the model with the chips turned out to be the key to drive down cost and to drive up speed."
  - tbreak (Abbas Jaffar Ali), 1 Dec 2026, https://tbreak.com/amazon-ergo-open-weight-ai-model-trainium3sr/ : "Trainium3SR is a system that gives each phase its own chip."
- Caveat: benchmarks are Amazon's own runs. Turbo pricing not announced.

## 7. Software that rewrites itself or builds its own tools (DROPPED)

- No dated, sourced story in 21 Nov to 5 Dec 2026 found. Nearest: Self-Harness (VentureBeat, 22 Jun 2026, outside window). Note: story 8 contains a live example (Claude Code built its own diagnostic tools mid-investigation).

## 8. Overclocker uses Claude Code to find a hidden RTX 3050 power limit (confirmed)

- What happened: Overclocker SkatterBencher had been stuck for three years with a graphics card that throttled itself for no visible reason; with Claude Code he found a hidden 37.5-watt limit on one power rail in the card's firmware table in about three hours of active work. Claude built the measuring tools fast but often misread the results, and it was the measurements and the human challenging them that found the cause.
- Date: 3 December 2026.
- How it works: Claude wrote small test programs and a live monitor, ran them over a remote link, logged clock and power data, and narrowed the throttle to one row of a settings table.
- Key number: FurMark score up 17.9% at 50 W (unstable); 14.7% at 45 W, the highest stable setting.
- Sources:
  - Primary, SkatterBencher, 3 Dec 2026, https://skatterbencher.com/2026/12/03/claude-fixed-my-rtx-3050/ : "Our AI assistant was extremely fast at building instruments but often wrong in its initial interpretation."
  - Wccftech (Sebastian Castellanos), 3 Dec 2026, https://wccftech.com/overclocker-uses-claude-ai-to-unlock-hidden-nvidia-rtx-3050-power-limit-boosting-performance-by-nearly-18/ : "developed bespoke diagnostic tools to investigate the underlying cause of the throttling."
  - Club386 (Fahd Temsamani), 3 Dec 2026, https://www.club386.com/?p=165469 : "Nvidia had set a threshold that limited power in the vBIOS, set to 37.5W by default."
  - VGTimes (Arkadiy Andrienko), 3 Dec 2026, https://vgtimes.com/tech-and-hardware/176674-claude-code-helps-overclocker-boost-rtx-3050-furmark-score-by-17.9.html : "The 50 W setting wasn't stable,"
  - Lead, Slashdot firehose (undated on page), https://slashdot.org/firehose.pl?op=view&id=186959595 : "automating testing and data collection proved invaluable in locating hidden power limit."
- Caveat: one card and one firmware; raising the limit can stress parts. Club386 cites 23% vs stock.

## Extra stories (23 Nov to 5 Dec)

None found that met the bar (primary plus two independent domains, under the hood, not regulation, safety, breaches or lawsuits). Searches turned up only items outside the window (Anthropic source control, 6 Nov; Harvey agentic retrieval, 19 Nov; Meta TLX, 10 Nov).
