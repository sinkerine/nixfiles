# Magpie routing for Hermes, Hindsight and Miniflux AI

Hermes uses Gemini Helium (`agy-cli/gemini-helium`). Hindsight uses Claude Haiku
5.5 (`claude/claude-haiku-5-5`). Miniflux AI summaries use GPT-6 Luna at low
effort (`codex/gpt-6-luna:low`). This is live service state, not Nix
configuration.

| Client | Magpie group | Gateway key |
| --- | --- | --- |
| Hermes on `reina` | `group/gemini-speed` | `hermes` |
| Hindsight (assistant, engineer, books) on `sachi` | `group/hindsight` | `hindsight` |
| Miniflux AI on `sachi` | `group/luna-low` | `miniflux-ai` |
| Pi and every other client | any group | `dummy` |

`group/hindsight` contains only `claude/claude-haiku-5-5:low`. The effort is pinned
in the group because Hindsight does not send its effort setting for this name.

## Codex quota

The `dummy` key can use all five Codex accounts, with a per-key account usage
cap on `reg5.openai` (`codex/reg5.openai@15cm.net · Team · 24e3de69`):

- `5 hours`: 90% (leaves 10% for `miniflux-ai` and parallel-turn overshoot)
- `7 days`: 95% (leaves 5% for `miniflux-ai`)

When `reg5.openai` reaches either cap (or its usage is unreadable), `dummy`
skips `reg5.openai` and routes to the other four Codex accounts up to 100%,
while `miniflux-ai` remains uncapped and can use the reserved headroom. Across
five Team accounts this keeps 99% of total 7-day quota and 98% of total 5-hour
quota available to `dummy`.

Set, inspect, or remove the caps on `sachi` (key ID from `gateway-key list`,
account from `quota codex`):

```sh
KEY='<dummy-key-id>'
ACCOUNT='codex/reg5.openai@15cm.net · Team · 24e3de69'
docker exec magpie-magpie-1 magpie gateway-key cap "$KEY" "$ACCOUNT" 90 --window '5 hours'
docker exec magpie-magpie-1 magpie gateway-key cap "$KEY" "$ACCOUNT" 95 --window '7 days'
docker exec magpie-magpie-1 magpie gateway-key cap "$KEY" list
docker exec magpie-magpie-1 magpie gateway-key cap "$KEY" off
```

The Miniflux AI key is `llm.api_key` in
`/pool/main/docker/available/miniflux/persist/miniflux-ai/config.yml`; restart
the `ai` service after changing it.

## Gemini quota

All Gemini models and clients share one Antigravity account's 5-hour and 7-day
windows. The `dummy` key is refused Gemini at 80% of the 5-hour window or 90% of
the 7-day window, which leaves the rest for Hermes: the `hermes` key has no limit.
The `hindsight` key has no limit either, but Hindsight uses the Claude
subscription's 5-hour and 7-day windows, shared with other Claude clients.

- These limits match only `agy-cli/gemini-*`. Codex, Claude and `group/agy-opus`
  are unaffected.
- Magpie reads this quota about every 10 minutes, and heavy use can consume about
  1% of the 5-hour window per minute. The 80% stop allows for that delay.
- At a stop, general clients get HTTP 429 `insufficient_quota` with the reset
  time. The Gemini groups do not switch to another model by themselves; Spec Kit
  leads hand executors over to Astra.
- An unknown reading counts as stopped, so general Gemini can be refused for up to
  about 10 minutes after a reset.

Neither `group/gemini-speed` nor `group/hindsight` has a fallback. When a Gemini
window is used up, Hermes stops working until it resets; the same applies to
Hindsight when a Claude window is used up. Hindsight work that needs the model, such as storing new memories, is delayed or
fails.

Helium can also return HTTP 503 (`16 agy processes are running`) under many
parallel requests. That limit is separate from quota and shared with other
Antigravity clients.

## Configuration

- Hermes: `~/.hermes/config.yaml` and `~/.hermes/profiles/*/config.yaml` on
  `reina`. Main, delegation and auxiliary models use `group/gemini-speed`; the
  `gemini` alias still selects `group/gemini`. Restart `hermes-gateway.service`
  after a change. Do not commit the gateway key.
- Hindsight: the containers already use `group/hindsight`, so changing the group
  in Magpie needs no restart. The key is in each stack's `.env` under
  `/pool/main/docker/available/hindsight{,-engineer,-books}/`; recreate only the
  Hindsight service (`docker compose up -d --no-deps <service>`) after changing it.
- A new Hermes profile or Hindsight instance must use its own client's key, not
  `dummykey`, or the general limits apply to it.

Run on `sachi`:

```sh
docker exec magpie-magpie-1 magpie quota agy-cli
docker exec magpie-magpie-1 magpie group show hindsight
docker exec magpie-magpie-1 magpie gateway-key list
```

To set the general limits (key ID from `gateway-key list`, account from
`quota agy-cli`; set them again if the Antigravity account changes):

```sh
KEY='<dummy-key-id>'
ACCOUNT='agy-cli/<account>'
docker exec magpie-magpie-1 magpie gateway-key limit "$KEY" add account \
  --account "$ACCOUNT" --window 'Gemini · 5 hours' --stop-at 80 \
  --model 're:^agy-cli/gemini-'
docker exec magpie-magpie-1 magpie gateway-key limit "$KEY" add account \
  --account "$ACCOUNT" --window 'Gemini · 7 days' --stop-at 90 \
  --model 're:^agy-cli/gemini-'
docker exec magpie-magpie-1 magpie gateway-key limit "$KEY" list
```

Keep the `Gemini ·` prefix: the Claude & GPT pool has windows with the same names.
`gateway-key limit "$KEY" off` removes every limit on the key.

To return Hindsight to Helium:

```sh
docker exec magpie-magpie-1 magpie group set hindsight models=agy-cli/gemini-helium:low
```
