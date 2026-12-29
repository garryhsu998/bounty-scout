# Fly.io Hack-mas 2026 - submission pack

Deadline: before midnight PST, Friday January 1, 2027.
Official page: https://fly.io/hackmas/

## Short description (for the submission form)

> Bounty Scout is a personal agent that lives on a Sprite and screens AI
> bounty opportunities every day. Most listings are traps: $2 prizes with
> thousands of entrants, entry fees, HUMAN_ONLY rules, region restrictions,
> or prize money that was never escrowed. Bounty Scout encodes my hard
> rules (free to enter, AI explicitly allowed, escrow confirmed, sane
> prize/competition maths, no trading/airdrop/boosting), scores every
> opportunity, and publishes a short daily shortlist - with rejection
> reasons - as a GitHub Issue through a Sprites connector, so the GitHub
> credential never enters the Sprite. It only screens and reports:
> registration, submission and payment always stay with me.

## Social post draft (X / Bluesky / LinkedIn / Reddit, tag @flydotio)

> I built Bounty Scout for Hack-mas: a personal agent on a @flydotio Sprite
> that screens AI bounty listings every day and rejects the traps - entry
> fees, HUMAN_ONLY rules, unescrowed prizes, $2 contests with 7,000
> entrants - then files a shortlist as a GitHub Issue via a Sprites
> connector. Demo: <DEMO_URL> Code: <REPO_URL>
>
> #Hackmas

Attach the 60-90s demo video or a dashboard screenshot.

## Demo script (60-90 seconds)

1. **Hook (0-10s)** - "Every day there are new AI bounties. Almost all of
   them waste your time."
   要点：每天都有新赏金，但绝大多数是浪费时间的陷阱。
2. **The traps (10-30s)** - Scroll the rejected list from the real
   2026-12-29 scan: Gitpay issues worth $0, a $400 prize that was never
   funded, HUMAN_ONLY contests, a Ukraine-only listing, 882 submissions
   chasing $20 prizes, deposits "unconfirmed".
   要点：展示真实扫描的被拒案例和每条的拒绝原因。
3. **The rules (30-45s)** - Show the screening rules panel: free entry,
   48h+, AI allowed, escrow confirmed, prize/competition maths.
   要点：规则就是产品的核心，宁可错杀不可误报。
4. **Qualified path (45-60s)** - Show the two labelled DEMO FIXTURE entries
   passing with scores, and say clearly they are fixtures demonstrating
   the pass path.
   要点：明确标注 demo，不要冒充真实任务。
5. **Connector (60-80s)** - Run `sprite-env connectors find github`, then
   `ALLOW_WRITE=1 python3 app.py scan --write-issue`; show the created
   GitHub Issue. Point out: no token in the Sprite, no Authorization
   header in the code.
   要点：凭据在 Sprite 之外，代码里没有 token。
6. **Close (80-90s)** - "Bounty Scout only screens and reports. I still
   register, submit and get paid myself."
   要点：安全边界收尾。

## Pre-submission checklist

- [ ] Fly.io account created; Free plan confirmed; no unexpected card charge
- [ ] Sprite created; project copied in; dashboard service registered and reachable
- [ ] GitHub connector connected; Sprite access allowed and **Saved** in dashboard
- [ ] `sprite-env connectors find github` shows `"match": "connected"`
- [ ] `python3 -m unittest discover -s tests -v` passes inside the Sprite
- [ ] One real shortlist issue created in your repo via the connector
- [ ] Code pushed to a public GitHub repo (no secrets, no .env)
- [ ] Demo URL opens publicly; demo video recorded (60-90s)
- [ ] Social post published with demo + @flydotio tag
- [ ] Submission form filled: code link, demo link, short description
- [ ] Submitted before midnight PST, January 1, 2027
