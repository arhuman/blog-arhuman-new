+++
author = "Arnaud (Arhuman) ASSAD"
date = "2026-12-15"
lastmod = "2026-12-16"
translationKey = "automated_code_quality_audit_360_repos"
title = "I Ran an Automated Code Quality Audit on 360 GitHub Repositories. Here's What I'd Fix First."
linktitle = "Automated Code Quality Audit of 360 GitHub Repos"
seotitle = "Automated Code Quality Audit of 360 GitHub Repos"
images = ["img/ci-checks-critical-findings-share.png"]
description = "9,782 findings from an automated code quality audit of 360 GitHub repositories: where sign-in and billing break, why timeouts matter, which CI checks help."
type = "post"
tags = ["code quality", "code audit", "automated code review", "security", "GitHub", "CI", "Software Development", "AI", "Test"]
categories = ["Article"]
draft = false
+++

*Data: 360 public repositories reviewed between 14 November and 14 December 2026. I build [KwalitAI](https://kwalitai.com), the automated review used for this study. [Method and limits](#method).*

> **Key numbers**
> - 9,782 findings across 360 repositories. Not one repository came back clean.
> - 31% had at least one critical finding, and 98% at least one high or critical one.
> - Broken authorization caused 93 of the 207 critical findings: the code that decides who may sign in, and who may see what.
> - The most common finding was an outbound call with no timeout: 1,434 of them, in 221 repositories (61%).
> - Repositories with a blocking security scanner in CI: 7% had a critical finding. Without one: 32%.
> - One published contact address in ten bounced, including security@ addresses listed in SECURITY.md.

**What I'd fix first.** If I were taking over one of these codebases tomorrow, I'd start with three things: who can reach which customer's data, what billing does after a restart or a refund, and which external calls can stall sign-in or checkout. Those are the failures a customer feels and a business pays for.

For a month I ran [KwalitAI](https://kwalitai.com), an automated code quality review, on public GitHub repositories: SaaS products, developer tools, AI agents, side projects with paying users. Each review reads the code, runs the project's own checks, and grades six axes from architecture to security. A finding records what fails, where, and what a user would see. Serious security findings were reported privately to the maintainers: so far 18 advisories have been published, with 1 CVE, and maintainers have accepted 54 credits.

The question I kept asking while reading the reports was not "what is wrong most often" but "what would I fix first if this were my codebase tomorrow". The two answers differ, and that difference is the point of this article.

**In this article:**

- [The most common code quality issues](#most-common)
- [The most common code quality issues by programming language](#languages)
- [What causes the most critical security vulnerabilities](#fix-first)
- [The most common billing bugs](#billing)
- [Why HTTP calls need a timeout](#timeouts)
- [Do CI checks improve code quality?](#ci-gates)
- [Are popular repositories more secure?](#popularity)
- [How many contact emails actually work](#contact)
- [What to check before taking over a codebase](#takeover)
- [Method and limits](#method)

## What are the most common code quality issues in GitHub repositories? {#most-common}

**Short answer: outbound calls with no timeout, dead code, and business logic that does not do what it claims.** Security issues are not the most frequent, but they are the most severe.

| Finding | Findings | Repositories |
|---|---|---|
| Outbound call with no timeout or deadline | 1,434 | 221 |
| Dead code, unused exports | 1,336 | |
| Business logic that contradicts its own spec or docs | 1,111 | |
| Supply chain: unpinned GitHub Actions, missing lockfiles, ad hoc installs | 600 | 184 with unpinned actions |
| Authorization logic | 591 | |
| A quality check that is missing or not wired into CI | 512 | |

Two patterns from this list deserve their own sections, because they are where an incident costs money: sign-in and billing.

## What are the most common code quality issues by programming language? {#languages}

**Short answer: mostly not. The same problems top the list in every language, with one exception: outbound calls with no timeout are mainly a TypeScript and JavaScript finding.**

Share of repositories with each finding, by the repository's main language on GitHub:

| Finding | TypeScript / JavaScript | Go | Python | Rust | Other |
|---|---|---|---|---|---|
| Business logic that contradicts its own spec or docs | 90% | 84% | 85% | 87% | 92% |
| Dead code, unused exports or dependencies | 89% | 75% | 74% | 59% | 65% |
| Outbound call with no timeout or deadline | 84% | 45% | 32% | 49% | 43% |
| A quality check that is missing or not wired into CI | 73% | 78% | 91% | 82% | 78% |
| Supply chain: unpinned GitHub Actions, missing lockfiles, ad hoc installs | 67% | 75% | 81% | 69% | 80% |
| Performance design | 35% | 29% | 45% | 51% | 63% |
| Repositories | 162 | 51 | 47 | 39 | 60 |

- **Timeouts are a JavaScript habit.** In TypeScript and JavaScript repositories, 1,115 of the 1,132 calls with no timeout are `fetch` calls with no abort signal, which Node.js lets wait up to five minutes ([see below](#timeouts)). In Go, where most I/O takes a `context.Context`, fewer than half the repositories have one.
- **Python repositories check the least in CI.** 91% have a quality check that is missing, failing or never run, the highest share of the five groups.
- **Business logic that contradicts its own documentation is everywhere**, between 84% and 92% whatever the language: no compiler or linter catches a rule the code was supposed to follow.

Critical findings by language, counted on the latest version of the review engine only (1.47 and later), so that every repository is judged by the same rules:

| | TypeScript / JavaScript | Go | Python | Rust | Other |
|---|---|---|---|---|---|
| Repositories reviewed with this version | 74 | 24 | 20 | 20 | 35 |
| At least one critical finding | 18% | 33% | 20% | 25% | 14% |
| High or critical findings per repository | 6.0 | 8.8 | 4.7 | 4.6 | 4.3 |

Go comes out highest, but on 24 repositories, so read it as a signal rather than a ranking. Two limits apply to the whole section: a repository counts under its main language only (a Python backend with a TypeScript front end counts as Python), and the static tools differ by language, so part of a gap between two languages can come from what each tool detects. Code complexity is left out of this comparison, because it was not measured the same way in every language during the study.

## What causes the most critical security vulnerabilities? {#fix-first}

**Short answer: broken authorization, the code that decides who a user is and what they may see.** Authorization logic produced 591 findings, 323 of them high or critical, and 93 of the 207 critical findings in the whole study.

The critical ones rarely look exotic. The same shapes came back again and again:

- **A protected route that is not on the list of protected routes.** The middleware is correct; the list it reads is incomplete.
- **A serverless function with JWT verification turned off, running with an admin database key.** Seen in 9 repositories, all on Supabase edge functions.
- **A service listening on 0.0.0.0 with no authentication**, because it was "only meant for local use": 43 repositories at high or critical.
- **TLS certificate checks disabled** (`rejectUnauthorized: false`) in 13 repositories.
- **Text generated by a language model passed to `eval` or `exec`** in 10 repositories.
- **A "TODO: auth" comment shipped to production** in 8.

Some of these are now fixed and public, so I can show what they looked like:

- In a SAML integration, the caller could choose which organization they signed into, so users of one organization received the events of another ([AgentShield, GHSA-wr33-6j8f-7427](https://github.com/RitualDev-Lab/AgentShield/security/advisories/GHSA-wr33-6j8f-7427)).
- Organization admins could take over system administrator accounts ([VoidLLM, GHSA-f8jf-hf8v-wh37](https://github.com/voidmind-io/voidllm/security/advisories/GHSA-f8jf-hf8v-wh37), rated critical).
- In hosted mode, an organization owner could claim another company's email domain and sign in as its users ([costgrid, security acknowledgments](https://github.com/tbuica-droid/costgrid/blob/main/.github/SECURITY.md#security-acknowledgments)).

None of these needs an advanced attacker. Each one is a single request that the code accepts when it should refuse it.

## What are the most common billing bugs in SaaS code? {#billing}

**Short answer: bugs in the states nobody tests: a refund during a redemption, a restart during a billing cycle, a plan change from the admin console.** These are correctness findings, not security ones, and a scanner will not flag them. A customer or an accountant finds them.

Three fixed and public examples:

- A refund arriving while a gift code was being redeemed could leave the paid plan switched on, or make the refunded code usable again ([aimyear-mcp, commit 8ae238f](https://github.com/Yahhi/aimyear-mcp/commit/8ae238f)).
- Recurring invoices stopped being created after any restart, while the subscriptions still showed as active ([slimfact, commit 4856a44](https://github.com/simsustech/slimfact/commit/4856a44)).
- Changing an organization's plan from the admin console left its seat limit at one invite ([engram, pull request 848](https://github.com/get-engram/engram/pull/848)).

The third one illustrates a category we saw 163 times: the code contradicts its own documentation, or the instructions in a CLAUDE.md or AGENTS.md file that an AI coding agent was supposed to follow.

*See how a KwalitAI report documents a finding like this, from the affected code to the recommended fix: [the sample audit report](https://kwalitai.com/sample).*

## Why do HTTP calls need a timeout? {#timeouts}

**Short answer: because the default in most HTTP clients is to wait a very long time, or forever, and while the code waits, the user waits, and so does whatever the code is holding.**

The defaults are worth knowing by heart:

- **Python requests**: "If no timeout is specified explicitly, requests do not time out." ([requests docs](https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts))
- **Go net/http**: "A Timeout of zero means no timeout", and `http.DefaultClient` has a zero timeout. ([Go docs](https://pkg.go.dev/net/http#Client))
- **Node.js fetch (undici)**: 300 seconds for headers, then 300 more for the body. ([undici docs](https://github.com/nodejs/undici/blob/main/docs/docs/api/Client.md))

A missing timeout is a correctness bug most days and an incident on the day a provider slows down. Among the findings, at least 123 high or critical ones (59 repositories) sat on a sign-in path, and at least 58 (39 repositories) on a payment or billing path (counted by keywords in the finding text, so a lower bound). What they look like, with project details removed:

- **Checkout.** A checkout endpoint calls the payment provider with no timeout. If the provider stalls, the buyer stares at a spinner for up to five minutes, and the page's fallback never runs because the browser call has no timeout either.
- **Sign-in.** An OAuth callback calls the identity provider, then its user info endpoint, each with no timeout: up to ten minutes for one login when the provider hangs.
- **Every sign-in at once.** A captcha verification call with no timeout: when the captcha service stalls, every protected sign-in stalls with it.
- **A database lock held while waiting.** A token refresh to a third-party API runs inside a database transaction that locks the row. A slow provider means the lock is held for minutes, and every other request for that account queues behind it.
- **Shared capacity.** A webhook fired to a user-configured URL holds one of the runtime's 256 outbound connection slots for as long as the receiver stalls. A few slow receivers are enough to starve everyone else.

The fix is usually one line. A public one: [Tindra 1.8.1](https://github.com/blendbyte/tindra/releases/tag/v1.8.1) notes that "SSO sign-in no longer hangs when the identity provider stops responding": calls to the identity providers now time out after 10 seconds.

The fix has a second half on billing paths. Once a call can time out, someone will retry it, and a retried payment call can charge twice. Stripe's answer is idempotency keys: a retry with the same key is processed once ([Stripe engineering blog](https://stripe.com/blog/idempotency)). Retries need limits too: Square traced a 2017 outage of its merchant authentication service to retries with "a high upper bound (500) and no backoff causing a harmful feedback loop" ([Square incident summary](https://developer.squareup.com/blog/incident-summary-2017-03-16/)). AWS's guidance on [timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) is the reference on the topic.

## Do CI checks improve code quality? {#ci-gates}

**Short answer: repositories with CI checks had about half as many critical findings, though this study shows a correlation, not a cause.** The comparison below leaves out the findings that report a missing check, so a repository is not counted as worse simply for lacking the check being compared.

| Repositories with... | n (with / without) | At least one critical | Critical per repo | High per repo |
|---|---|---|---|---|
| CI of any kind | 299 / 52 | 27% / 44% | 0.45 / 1.00 | 6.4 / 8.0 |
| Tests run in CI | 213 / 93 | 24% / 40% | 0.45 / 0.86 | 6.2 / 8.2 |
| Type checking in CI | 179 / 133 | 26% / 35% | 0.46 / 0.74 | 6.3 / 7.4 |
| A dependency update bot | 103 / 248 | 26% / 31% | 0.30 / 0.63 | 5.0 / 7.3 |
| A blocking security scanner | 27 / 256 | 7% / 32% | 0.07 / 0.66 | 3.8 / 7.6 |

The effect grows with the number of checks: 40% of repositories with none of the six checks we track had a critical finding, 32% with one or two, 23% with three or four and 8% with five or six (only 12 repositories).

![Share of repositories with at least one critical finding: 40% with no CI checks (103 repositories), 32% with one or two (98), 23% with three or four (129), 8% with five or six (12)](/img/ci-checks-critical-findings.svg)

Size does not explain it away. Repositories without CI were smaller (median 183 commits against 413), so they should have had fewer bugs, not more. And among repositories with 200 commits or more, the gap remains: 31% of those with CI had a critical finding, against 56% without.

What tooling did not change: medium findings, about 17 per repository with or without checks. Checks catch the loud bugs. The quiet ones (a wrong rounding rule, a state nobody tested) need someone, or something, to read the code.

The most striking number in the study: **85% of repositories had CI, but only 9.5% ran a security scanner that could fail the build.** Of the high findings, about two thirds matched a pattern an existing tool or a simple custom rule could catch, by our classification. That tool was absent or not blocking. Only 135 of 2,840 high findings got past a check that was wired and passing.

## Are popular GitHub repositories more secure? {#popularity}

**No.** Repositories with 1,000 stars or more had the lowest average security grade in the study (4.5 out of 10) and 39% of them had a critical finding, against 27% for repositories with no stars. Size plays a part: popular projects are older and larger, and repositories past 5,000 commits had a critical finding 62.5% of the time. Popularity tells you people use the code, not that anyone has read it.

## How many published contact emails actually work? {#contact}

**About one in ten published addresses bounced.** I wrote to the maintainers of 294 of these projects, at the addresses they publish: README, SECURITY.md, website, GitHub profile. Of 393 addresses, 43 bounced (10.9%):

- 27 did not exist (user unknown),
- 8 were on a domain with no mail server,
- 8 were refused by policy: closed mailing groups, relays refusing outside mail.

Projects built with an AI app generator fared worst: 8 of the 17 apps built with Lovable that I tried to reach had an address that bounced. At least four security@ addresses bounced, several of them named in the project's own SECURITY.md. The starkest case: for three projects, every published address failed, and a security report could never be delivered. Eight more projects published no usable address at all.

A dead contact address is a quality defect like any other. A user who finds a billing error, or a researcher who finds a vulnerability, has nowhere to send it, and the project looks abandoned even when it is not. Send a test email to the address in your SECURITY.md today; it takes a minute.

## What to check before taking over a codebase? {#takeover}

**Short answer: timeouts on outbound calls, how access to customer data is enforced, and which checks can actually block a release.**

If I were buying a product, taking over a codebase from an agency, or preparing a release, I would ask three questions before any other:

1. **What happens when each external service stops answering?** Look for a timeout on every outbound call that a user or a payment waits on.
2. **How do we know a customer can only reach their own data?** Ask for the list of protected routes and the test that proves a route not on it is refused.
3. **Which checks actually block a release?** Not which tools are installed: which ones can fail the build today.

These are the three questions I'd ask first in any codebase handover.

*Want to see what a finding looks like in full? [The sample audit report](https://kwalitai.com/sample) shows each finding with its location, its consequence and the recommended fix. You can also [request a free evaluation](https://kwalitai.com/evaluate) of a public repository, or [order a full audit](https://kwalitai.com/pricing): findings in priority order, the code behind each one, and a verification review within 90 days, for €490. Several repositories, private code, or a review before an acquisition? [Get in touch](https://kwalitai.com/contact).*

## Method and limits {#method}

- **Sample.** 360 distinct public GitHub repositories, reviewed between 14 November and 14 December 2026 (379 review runs). Each repository counts once, with its latest review: findings from earlier runs, and from a second review directory of the same repository, are left out. Mostly TypeScript (148), Go (51), Python (47) and Rust (40). Median age 229 days, median 353 commits, median 7 stars. The sample is not random: repositories were chosen among recently launched products, indie projects and commercial open source.
- **The review.** KwalitAI is an automated review that combines static tools with a language model reading the code. It grades six axes from 1 to 10; [the method page](https://kwalitai.com/method) describes the grading. The review engine improved during the period (versions 1.24 to 1.48); finer comparisons, such as by repository age, use only the latest versions.
- **Correlation, not causation.** Teams that run security scanners probably also take care of everything else. The scanner group (27 repositories) and the five-or-six-checks group (12) are small.
- **Data availability.** Some figures cover fewer than 360 repositories: CI metadata could not be read for every repository, 7 repositories were deleted or made private after review, and check coverage could not be measured everywhere. Each table gives its n.
- **Per-language counts.** They cover 359 repositories: the first version counted one private repository by mistake and merged two others.
- **Detectability** ("a tool could have caught it") is a classification made by the review, not a measurement of how each tool performs.
- **Disclosure.** Serious security findings were reported privately to maintainers: 171 reports sent, 18 advisories published, 1 CVE, 54 credits accepted. No repository is named here unless its fix is public. The fixes are listed on [the credits page](https://kwalitai.com/credits).
