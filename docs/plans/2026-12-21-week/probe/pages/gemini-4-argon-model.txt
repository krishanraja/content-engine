> ## AI Agent Context
> - Full documentation index: https://aistudio.google.com/llms.txt
> - Gemini Docs MCP server (consistent live info): https://gemini-api-docs-mcp.dev
> - Coding agent skills & setup guide: https://aistudio.google.com/docs/coding-agents.md
> - Step-by-step agent setup instructions: https://aistudio.google.com/docs/agent-setup-prompt.md

# Gemini 4 Argon

{% callout type="caution" %}
  Gemini 4 Argon (`gemini-4-argon`) is
  [deprecated](/docs/deprecations#gemini-4-models). Effective December 15, 2026,
  it will no longer be available to select in Google AI Studio. API requests to
  `gemini-4-argon` will automatically route to
  [Gemini 4 Carbon (`gemini-4-carbon`)](/docs/models/gemini-4-carbon) at
  [Gemini 4 Carbon rates](/docs/pricing#gemini-4-carbon).

  Both models share the same API schema, rate limits, and Standard, Batch, Flex,
  and Priority rates. `gemini-4-carbon` can spend more thinking tokens. Review the
  [Gemini 4 Carbon migration guide](/docs/whats-new-gemini-4-carbon#migrate-from-gemini-4-argon)
  or the
  [Gemini 4 Neon migration guide](/docs/whats-new-gemini-4-neon#migrate-from-gemini-4)
  before December 15, 2026. Update your model string to `gemini-4-carbon`, or use
  [Gemini 4 Neon (`gemini-4-neon`)](/docs/models/gemini-4-neon) for faster
  responses.

{% /callout %}

Gemini 4 Argon (`gemini-4-argon`) is a deprecated Gemini 4 frontier reasoning model. Starting December 15, 2026, API requests automatically route to [Gemini 4 Carbon](/docs/models/gemini-4-carbon). Like Carbon, it supports a unified 1M-token context window and [long decode](/docs/long-decode) up to 1M tokens.

## Documentation  {% id="documentation" %}

Visit [What's new in Gemini 4 Argon](/docs/whats-new-gemini-4-argon) for reference coverage of features and API details. For upgrade options, see the [Gemini 4 Carbon migration guide](/docs/whats-new-gemini-4-carbon#migrate-from-gemini-4-argon) or [Choosing a model](/docs/choosing-a-model).

## gemini-4-argon  {% id="gemini-4-argon" %}

{% table variant="model" %}
  * Property
  * Description

  ---

  *     {% section class="model-property" %}
  {% icon name="id_card" /%}Model code

    {% /section %}

  * `gemini-4-argon`

  ---

  *     {% section class="model-property" %}
  {% icon name="save" /%}Supported data types

    {% /section %}

  *     **Inputs** Text, Image, Video, Audio, and [Documents](/docs/document-processing) (PDF, Office, OpenDocument)

    **Output** Text


  ---

  *     {% section class="model-property" %}
  {% icon name="token_auto" /%}Token limits{% sup %}[[*]](/docs/tokens){% /sup %}

    {% /section %}

  *     **Context window (unified input and output token limit)** 1,048,576

    **Max output** 65,536 (default synchronous) / up to 1,048,576 (with [long decode](/docs/long-decode))


  ---

  *     {% section class="model-property" %}
  {% icon name="handyman" /%}Capabilities

    {% /section %}

  *     {% section class="three-column-grid" %}
  {% section %}
  [**Agentic video understanding**](/docs/video-understanding#agentic-video-understanding)

  {% badge label=Supported (defaults to static) type="supported" /%}

  {% /section %}

  {% section %}
  [**Audio generation**](/docs/speech-generation)

  {% badge type="not-supported" /%}

  {% /section %}

  {% section %}
  [**Code execution**](/docs/code-execution)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Computer use**](/docs/computer-use)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Context caching**](/docs/caching)

  {% badge label=Supported (Implicit only) type="supported" /%}

  Note: Explicit caching is not supported.

  {% /section %}

  {% section %}
  [**File search**](/docs/file-search)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Function calling**](/docs/function-calling)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Grounding with Google Maps**](/docs/maps-grounding)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Grounding with Google Search**](/docs/google-search)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Image generation**](/docs/image-generation)

  {% badge type="not-supported" /%}

  {% /section %}

  {% section %}
  [**Live API**](/docs/live-api)

  {% badge type="not-supported" /%}

  {% /section %}

  {% section %}
  [**Structured outputs**](/docs/structured-output)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Thinking**](/docs/thinking)

  {% badge label=Supported (low, medium, high) type="supported" /%}

  {% /section %}

  {% section %}
  [**Tool retrieval**](/docs/tool-retrieval)

  {% badge label=Supported (Preview) type="supported" /%}

  {% /section %}

  {% section %}
  [**URL context**](/docs/url-context)

  {% badge type="supported" /%}

  {% /section %}

    {% /section %}


  ---

  *     {% section class="model-property" %}
  {% icon name="speed" /%}Consumption options

    {% /section %}

  *     {% section class="three-column-grid" %}
  {% section %}
  [**Batch API**](/docs/batch-api)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Flex inference**](/docs/flex-inference)

  {% badge type="supported" /%}

  {% /section %}

  {% section %}
  [**Priority inference**](/docs/priority-inference)

  {% badge type="supported" /%}

  {% /section %}

    {% /section %}


  ---

  *     {% section class="model-property" %}
  {% icon name="123" /%}Versions

    {% /section %}

  *     Read the [model version patterns](/docs/models#model-versions) for more details.

    *   Deprecated: `gemini-4-argon` (effective December 15, 2026, automatically routed to `gemini-4-carbon`)


  ---

  *     {% section class="model-property" %}
  {% icon name="calendar_month" /%}Latest update

    {% /section %}

  * October 2026

  ---

  *     {% section class="model-property" %}
  {% icon name="id_card" /%}Model card

    {% /section %}

  * [Model card](https://deepmind.google/models/model-cards/gemini-4-argon/)

  ---

  *     {% section class="model-property" %}
  {% icon name="paid" /%}Pricing

    {% /section %}

  * See [Pricing](/docs/models/gemini-4-argon#pricing) below.
{% /table %}

## Pricing  {% id="pricing" %}

{% callout type="note" %}
  Gemini 4 Argon is not available on the Free tier. Every token the model processes is counted and billed, including thinking tokens and internal tool system instructions and function declarations when using grounding.

{% /callout %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Not available
  * $4.00

  ---

  * Output price (including thinking tokens)
  * Not available
  * $20.00

  ---

  * Context caching price
  * Not available
  * $0.20   
  Implicit caching only (explicit caching is not supported).

  ---

  * Grounding with Google Search{% sup %}*{% /sup %}
  * Not available
  * 5,000 free search requests per month (shared across all Gemini 3 and newer models),
  then $14 per 1,000 requests (subject to a [daily cap](/docs/pricing#pricing-for-tools) of 1,500 requests per day).

  ---

  * Grounding with Google Maps
  * Not available
  * 5,000 requests per month (free, shared across all Gemini 3 and newer models), then $14 / 1,000
  search queries.

  ---

  * Used to improve our products
  * Not available
  * [No](/docs/terms)
  {% /table %}

  {% sup %}*{% /sup %} A customer-submitted request to Gemini may result in one or
    more queries to Google Search. You will be charged for each individual search
    query performed.
    

  {% /tab %}

  {% tab title="Batch" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Not available
  * $2.00

  ---

  * Output price (including thinking tokens)
  * Not available
  * $10.00

  ---

  * Context caching price
  * Not available
  * $0.10   
  Implicit caching only (explicit caching is not supported).

  ---

  * Used to improve our products
  * Not available
  * [No](/docs/terms)
  {% /table %}

  {% /tab %}

  {% tab title="Flex" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Not available
  * $2.00

  ---

  * Output price (including thinking tokens)
  * Not available
  * $10.00

  ---

  * Context caching price
  * Not available
  * $0.10   
  Implicit caching only (explicit caching is not supported).

  ---

  * Used to improve our products
  * Not available
  * [No](/docs/terms)
  {% /table %}

  {% /tab %}

  {% tab title="Priority" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Not available
  * $7.20

  ---

  * Output price (including thinking tokens)
  * Not available
  * $36.00

  ---

  * Context caching price
  * Not available
  * $0.36   
  Implicit caching only (explicit caching is not supported).

  ---

  * Grounding with Google Search{% sup %}*{% /sup %}
  * Not available
  * 5,000 free search requests per month (shared across all Gemini 3 and newer models),
  then $14 per 1,000 requests (subject to a [daily cap](/docs/pricing#pricing-for-tools) of 1,500 requests per day).

  ---

  * Grounding with Google Maps
  * Not available
  * 5,000 requests per month (free, shared across all Gemini 3 and newer models), then $14 / 1,000
  search queries.

  ---

  * Used to improve our products
  * Not available
  * [No](/docs/terms)
  {% /table %}

  {% sup %}*{% /sup %} A customer-submitted request to Gemini may result in one or
    more queries to Google Search. You will be charged for each individual search
    query performed.
    

  {% /tab %}

  {% tab title="Contributor" %}
  {% callout type="note" %}
  The Gemini API Contributor Tier is offered as a private preview on an
      invite-only basis. Speed and reliability are equivalent to
      [Standard Tier inference](/docs/optimization). Eligible users will be invited by
      email and see a callout in AI Studio.

  {% /callout %}

  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD{% sup %}*{% /sup %}

  ---

  * Input price
  * Not available
  * $2.00

  ---

  * Output price (including thinking tokens)
  * Not available
  * $10.00

  ---

  * Context caching price
  * Not available
  * $0.10   
  Implicit caching only (explicit caching is not supported).

  ---

  * Used to improve our products
  * Not available
  * [Yes](/docs/logs-policy#contributor-tier)
  {% /table %}

  {% sup %}*{% /sup %} Discounts and model availability are subject to change.
    

  {% /tab %}

{% /tabs %}

