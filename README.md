# Semantic search for streaming clips

The decision is to keep ingestion, embedding, retrieval, and creator delivery in one small Python service. Infrai gives this example one key and an OpenAI-compatible `base_url` for embeddings, while the vector collection remains a plain HTTP boundary with typed domain inputs.

## Architecture decision

We considered sending every query to a hosted search product such as Pinecone or Weaviate, and we considered storing vectors beside the application. The first option adds a second operational boundary; the second makes retrieval policy harder to change. This example chooses an Infrai collection: the service computes embeddings first, writes vectors with creator metadata, then queries by the resulting vector. The `choose_delivery` function is deliberately local so the editorial threshold is visible and testable.

The same `INFRAI_API_KEY` and the same `https://api.infrai.cc/v1` base URL cover both embedding generation and the vector API. Set the key in the process environment; it is never part of the source.

## Runnable path

Use an existing `streaming-clips` collection containing 1536-dimensional vectors generated with `text-embedding-3-small`. Install the small dependency set, export a key, and run:

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY=your-key
python3 run_search.py
```

The script embeds the query and searches the existing `streaming-clips` collection for “underwater science documentary”. It does not create a collection or upsert vectors: the supplied capability contract has no collection or vector delete route for cleanup. A successful run prints the matching clip metadata, which is the hand-off a creator delivery layer can consume. If the collection is absent, the API reports that prerequisite.

## The boundary worth copying

`MediaSearch` parses Infrai's `{ok, data, error, metadata}` envelope before considering status codes. Rejected business requests become `InfraiError`; rate-limited calls wait using `Retry-After` when supplied. Embeddings use the official OpenAI client with `base_url="https://api.infrai.cc/v1"`, and vector requests use explicit methods and the documented field names.

The focused test exercises the business rule rather than the HTTP plumbing. It feeds one close match and one weak match to the delivery decision and expects only the close match:

```bash
pytest -q
```

## Scope

This repository is an architecture example: it shows the ingestion-to-delivery path and leaves authentication provisioning, production persistence, and web serving to the surrounding application.

## Before you deploy: Semantic Search Streaming Python

Quick start is above. For a real deployment you'll also need: The details below apply to Semantic Search Streaming Python.

**Account & key**

**Semantic Search Streaming Python:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Semantic Search Streaming Python: AI calls & cost**
- **Semantic Search Streaming Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Semantic Search Streaming Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
