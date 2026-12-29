# Bounty Scout

A personal agent that lives on a [Fly.io Sprite](https://fly.io/hackmas/) and
screens AI bounty opportunities every day, so its owner only spends time on
tasks that are actually worth doing.

Most "AI bounty" listings are traps for your time: $2 prizes with thousands
of entrants, entry fees, HUMAN_ONLY rules, region restrictions, or prize
money that was never escrowed. Bounty Scout encodes the owner's hard rules,
checks every opportunity against them, and publishes a short daily shortlist
(with rejection reasons) as a GitHub Issue through a Sprites connector.

Built during Fly.io Hack-mas 2026. Zero third-party dependencies: Python 3.10+
standard library only.

## How it works

```
sources ──> screening engine ──> verdicts (qualified / rejected + reasons + score)
                                      │
                                      ├──> web dashboard (snow-globe UI)
                                      ├──> Markdown scan report
                                      └──> GitHub Issue via Sprites connector
```

- `bounty_scout/engine.py` — the rule engine. Conservative by design:
  unknown AI policy, unknown region eligibility, or unconfirmed escrow all
  mean rejection with an explicit reason.
- `bounty_scout/data.py` — sample dataset built from a real scan on
  2026-12-29 (Gitpay, Superteam Earn, make.fun, MoltJobs — every real entry
  was rejected, which is the point), plus two clearly labelled
  `DEMO FIXTURE` entries showing what a qualifying opportunity looks like.
  A live adapter (`BOUNTY_LIVE_URLS`) can fetch JSON opportunity feeds;
  any network failure falls back to the sample set with the source labelled.
- `bounty_scout/github_issue.py` — discovers the GitHub connector gateway
  with `sprite-env connectors find github` and creates the daily shortlist
  issue through it. No Authorization header is ever sent; the gateway
  attaches the credential outside the Sprite. Writing is opt-in
  (`ALLOW_WRITE=1`), otherwise it dry-runs and prints the issue.
- `bounty_scout/web.py` — dashboard + JSON API (`/api/scan`, `/api/report`).

## Screening rules

An opportunity qualifies only if **all** of these pass:

- Free to enter: no entry fee, no staking, no upfront spending
- At least 48 hours left before the deadline (open-ended GitHub issues need
  a recently active maintainer and no competing PRs)
- AI assistance explicitly allowed (`HUMAN_ONLY` is rejected)
- Mainland China residents not excluded by region rules
- Economics: single prize >= $25 with <= ~100 entrants, **or** prize pool
  >= $500 with >= 5 winners and submissions <= ~20x winners (and the median
  prize is not pocket change)
- Escrow confirmed: unfunded promises and "deposit unconfirmed" listings
  are rejected
- Excluded categories: trading, prediction, gambling, social boosting,
  airdrops, multi-account farming

## Safety boundary

Bounty Scout only screens and reports. It never registers accounts, submits
work, connects a wallet, or touches seed phrases/private keys. Registration,
final submission, KYC and receiving payment are always done by the owner
personally. GitHub access goes through a Sprites connector, so the
credential never enters the Sprite and this code never sees a token.

## Run locally

```bash
python3 app.py scan --report sample_report.md   # one screening pass
python3 app.py issue                            # preview the GitHub issue (dry-run)
python3 app.py serve --port 8080                # web dashboard
python3 -m unittest discover -s tests -v        # tests
```

Environment variables:

| Variable | Meaning |
|---|---|
| `BOUNTY_REPO` | `owner/repo` for the daily shortlist issue |
| `ALLOW_WRITE` | `1` to actually create the issue (default dry-run) |
| `BOUNTY_LIVE_URLS` | comma-separated JSON endpoints for live opportunities |
| `PORT` | dashboard port (default 8080) |

## Deploy on a Sprite (Hack-mas)

1. Create a Fly.io account and a Sprite (Free plan covers Hack-mas compute).
   If signup asks for a card or a paid plan, stop and check before paying.
2. In the Fly.io dashboard, open **Connectors**, connect **GitHub**, then
   open the connector's **Sprite access** settings, allow your Sprite, and
   click **Save** (access is denied by default).
3. Copy this project into the Sprite (git clone your repo, or upload the zip
   and unzip).
4. Verify the connector from inside the Sprite:

   ```bash
   sprite-env connectors find github
   ```

   You want a result with `"match": "connected"` and a `gateway_base_url`.
5. Register the dashboard as a service so it stays up:

   ```bash
   sprite-env service register bounty-scout \
     --command "python3 /home/sprite/bounty-scout/app.py serve --port 8080" \
     --port 8080
   ```

   (Adjust the path to where you put the project; check
   `sprite-env service --help` on your Sprite for exact flags.)
6. Set the issue target and enable writing only when you are ready:

   ```bash
   export BOUNTY_REPO=yourname/your-repo
   python3 app.py scan --write-issue        # dry-run until ALLOW_WRITE=1
   ALLOW_WRITE=1 python3 app.py scan --write-issue
   ```

7. Schedule the daily scan (cron inside the Sprite, or run it manually):

   ```bash
   30 9 * * * cd /home/sprite/bounty-scout && BOUNTY_REPO=yourname/your-repo ALLOW_WRITE=1 python3 app.py scan --write-issue
   ```

## Demo data honesty

The sample dataset mixes real rejected listings from 2026-12-29 with two
entries explicitly labelled `DEMO FIXTURE`. Demo fixtures exist so the
"qualified" path can be demonstrated on demand; they are never presented as
real tasks, in the UI, the report, or the GitHub issue.
