# FreeLLMAPI: isolated research setup

The existing optional `LocalLLMClient` speaks the OpenAI-compatible chat protocol used by [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi). No new dependency is needed. The router is a separately installed, single-user research service; it does not provide provider accounts or keys, guarantee free capacity, or validate a model. Follow its installation instructions, configure your own eligible provider and obtain a router unified key. Provider terms and limits apply.

**Privacy:** a locally running router may forward each request and its context to an external provider, even if the router itself runs on the same machine. HomzDoctor prompts can contain patient queries and retrieved record content. Use only fictional, non-identifying test data. Do not send real patient or sensitive records, and do not use this integration for clinical decisions. Keep the router private, protect credentials and consult the provider's data handling terms. Do not expose its single-user dashboard publicly.

For an isolated research copy running on the same host as the router, after reviewing these boundaries, configure the backend process environment (store the key as a secret, never in Git):

```env
LOCAL_LLM_BASE_URL=http://127.0.0.1:3001/v1
LOCAL_LLM_MODEL=auto
LOCAL_LLM_API_KEY=<router-unified-key>
```

Leave these variables empty to keep the default offline behavior. `127.0.0.1` means the same host or network namespace as the backend; it will not reach a router on your own computer from a remote cloud or serverless deployment. Do not expose a router to the internet to work around that. Configuring an endpoint does not validate a model, turn the deployed UI's AI features on, or establish that a provider accepts the key. Check the model's returned identity and service errors in the isolated environment; use fictional prompts only. Rate limits and outages are expected.

Run the protocol checks from `backend/`:

```sh
python -m unittest discover -s tests -p 'test_freellmapi_compat.py' -v
```

These tests use a simulated local server only. Passing them establishes compatibility with the mocked OpenAI-style HTTP contract; it does **not** prove a live FreeLLMAPI instance, provider, key, model, or clinical performance is working.

## Separate synthetic Kilo probe

An independent, bodyless `POST /api/v1/research/synthetic-kilo` is disabled by default. If explicitly enabled on an isolated non-production copy, it accepts only an authenticated admin, sends the fixed prompt “What is 2 plus 2? Reply only with one number.” to the pinned `baidu/ernie-5.5-flash-preview:free` model via Kilo, and returns only provider, status, and latency. It accepts no request body and does not retrieve or transmit patient data. This tests Kilo directly, not a FreeLLMAPI router. The application’s existing chat configuration and routes are unchanged.

The probe reserves a database-backed quota before making a request: at most one request per administrator per hour and one request globally per minute, including failed upstream calls. It fails closed if quota storage is unavailable. For an isolated Vercel preview it requires a shared PostgreSQL database; ephemeral SQLite cannot enforce a cross-instance limit. On startup it creates its own quota table only when explicitly enabled; no table is created in the application database while the probe is disabled. The endpoint refuses to enable for production environments.

Before any preview activation, provision a **separate empty preview PostgreSQL database** and an existing preview administrator. Review Kilo’s current provider terms and data handling. Configure `SYNTHETIC_KILO_ENABLED=1` and `SYNTHETIC_KILO_ISOLATED_DB=1` only in that non-production environment; the latter is an operator assertion, not an automated proof of database isolation. Set the preview environment classification to non-production. Verify the quota table exists if the host does not run application startup, then use an authenticated admin account to make a bodyless POST. Never put real records or production credentials into the preview. `503` means the probe is unavailable, and `429` means the application limit was reached; an upstream quota or outage may also make a call unavailable. Reset the flags after testing. Do not expose a FreeLLMAPI router or its dashboard publicly.

The automated probe tests use mocked upstream responses and local isolated SQLite; they do not prove live provider availability, preview configuration, or medical performance. An actual provider request sends the fixed nonmedical prompt to Kilo and its pinned upstream provider.
