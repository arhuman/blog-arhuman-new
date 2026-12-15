+++
author = "Arnaud (Arhuman) ASSAD"
translationKey = "code_audit"
title = "Code Quality: How to Evaluate a Repository"
description = "How to evaluate the real quality of a code repository in the AI era: maintainability, safety and reliability beyond a mere \"it works\"."
type = "post"
date = '2026-05-30T02:00:07+01:00'
lastmod = "2026-12-15"
categories = ["Article"]
tags = ["AI", "Software Development", "Doolta"]
+++

> **For every complex problem there is an answer that is clear, simple, and wrong.**  
> H. L. Mencken

I have spent years looking for elegant solutions to complex problems.

Today, one of them is giving me a particularly hard time:

**How do you evaluate the real quality of a source code repository?**

With AI, the challenge has changed. It is no longer just "does it work?", but:  
**Will this code still be maintainable, safe and reliable six months from now?**

## Why code quality remains hard to measure.

Behind this seemingly simple question, everything quickly becomes subjective.

Should you rely on a standard? Or should you embrace a more empirical evaluation, grounded in what actually makes a repository pleasant or painful to maintain: readability, cognitive complexity, coupling, relevance of data structures and algorithms?

I am not even talking about the many ways of defining quality depending on the goal pursued.[^1]

Quality always depends on context: criticality, business constraints, expected lifespan, expected performance, acceptable level of risk.

Since I am mostly interested in repositories produced largely, or even entirely, with the help of AI, I define quality code here as code that does what is expected of it, in a way that is performant, frugal, secure, and simple enough to remain maintainable.

Put this way, it does not sound very objective, which is why I felt it necessary to choose a model-based evaluation approach to bring some objectivity to my process.

But before talking about the model, let's go back to the goal.

## The need to measure in the face of AI slop.

Each model or standard defining software quality targets a goal that can be (sometimes subtly) different:
DORA targets devops/delivery performance
CMMI targets the maturity of the development process
CVSS targets the security of IT systems

That is why I need to tell you about my goal before telling you about the model I chose.

I am one of those who believe it is harder to improve something you cannot measure.
That is why I have always tried to measure the quality of the code produced in order to improve it.
And the arrival of AI, along with the specter of AI slop, has made this need even more pressing.

I do not think AI inherently produces lower quality code. I rather think it acts as an amplifier: it improves the work of a good developer, but can produce an abomination in the hands of a vibe coder lacking theoretical foundations.

But this hypothesis needs to be validated: that is why I need an objective way to measure the quality of different repositories.

## KISS: a simple model for a complex reality.

I chose not to reuse one of the existing models, for several reasons:

* Most of the models I know are not practical enough for my taste
* I wanted to start with something simple (KISS)
* I wanted to be able to use current tools on current problems
* I think there is still room for innovation

## From intuition to metric.

So I am not trying to produce an absolute truth, but a grid stable enough to compare repositories, spot risks, and guide improvements.

For my first trials I chose a simple model with a score out of 10[^2] on each of 6 axes:

| Axis                         | What I look for                                                                                               | Typical weak signal                                                                                        |
| --------------------------- | --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| **Architecture**            | Clear responsibilities, controlled dependencies, modularity, separation of layers, clean configuration       | God object, circular dependencies, hardcoded configuration...                       |
| **Performance**             | Suitable algorithms, reasonable complexity, efficient use of resources, no unnecessary processing     | Costly loops, repeated queries, missing obvious cache, unnecessary full loads...                |
| **Consistency**              | Consistent conventions, homogeneous style, uniform code                    | Inconsistent styles, naming of files and variables, error and log handling...             |
| **Security**                | Secrets, authentication, authorization, input validation, minimal exposure, safe dependencies         | Committed `.env`, overly broad permissions, unvalidated inputs, missing access control, outdated dependencies |
| **Documentation**           | Project intent, installation, architecture, key decisions, known limits, consistency with the code | Incomplete README, outdated docs, no specs, comments contradicting the code      |
| **Correctness** | Tests, expected behavior, edge cases, error handling, robustness of critical workflows                | Abnormally rich features, known bugs not covered, no tests, ignored edge cases      |


Each of these scores comes with concrete improvement points.  

Before getting into the examples, let's look at the methodology used to validate this model.

I evaluated the score of several repositories:

* Popular ones, renowned for their quality
* Professional ones whose development and maintenance history I know well
* Vibe coded and unmaintainable according to their author (only 1)

Here, for example, is an excerpt from the evaluation of a Go repository renowned for its quality:

| Axis              | Score   | Comment |
|------------------|--------|-------------|
| **Architecture** | **9/10** | Package boundary enforced by `internal/`, about 57 analysis plugins following a uniform interface |
| **Performance**  | **8/10** | Dedicated `benchmark/` package + profiling available |
| **Consistency**   | **9/10** | `go vet` clean, uniform package layout, `.gitattributes` + `.prettierrc` configuration |
| **Security**     | **6/10** | **False positive**: the dependency vulnerability detected by the model is in fact fixed |
| **Documentation**| **9/10** | GoDoc per package, dedicated `gopls/doc/` site, detailed release notes and contribution guides |
| **Correctness**   | **8/10** | Excellent test coverage |


So far, the scores and audits produced corroborate the subjective evaluation and help refine the model.
One repository in particular proved instructive.

## Concrete criteria behind every score

For each axis, the model lists checkpoints that allow detailed feedback, to understand the issues and improve the code.

Here is an excerpt from the architecture section:

```
## Issues

- **High** `internal/api/server.go:105-114` — Cyclic dependency resolved via post-construction setters. Indicates a circular import at the domain level that should be resolved by extracting an event bus, a shared interface package, or merging closely-coupled domains.
- **High** `internal/authorization/gorm_pg_repository.go` (8,235 lines) — Repository file absorbs HTTP client calls to SAP (line 6991) and the absences API (via `utils.go`), email sending (via `misc.go`), and cache management. Repository layer should only mediate data access; side-effects belong in the service layer.
- **Medium** `internal/config` vs `internal/configuration` — confusingly similar package names for distinct domains (runtime config table vs. entity catalog). Rename to reduce cognitive load.
- **Medium** `internal/utils/misc/misc.go` — Lacks a single responsibility. Split into `internal/utils/httpclient`, `internal/utils/mail`, and keep only pure helpers in `misc`.
- **Low** `internal/api/server.go:46-48` — OTel endpoint, service name, and insecure flag hardcoded. Move to `internal/utils/config`.

## Strengths

- Clean `cmd/api/main.go` entry point: wires the router, DB, logger, and exits on error.
- Repository interfaces defined separately from implementations, enabling testability via mockery-generated mocks.
- `internal/models/` is dependency-free (imports only stdlib), consistent with the dependency-inversion principle.
- Pagination concern isolated behind `webstradev/gin-pagination` and applied uniformly at route level.
- OpenTelemetry setup present and wired, even if config is hardcoded.
```

## Case study: autopsy of a "vibe coded" app.

The most instructive case was handed to me by its own author: a feature-rich, working application that had become very hard to change.

This is exactly the kind of repository I was looking to evaluate: not broken code, but code that works while piling up a debt that is hard to see at first glance.

The model currently returns the following evaluation for this application:

| Axis              | Score   | Comment |
|------------------|--------|-------------|
| **Architecture** | **6/10** | Good modularity, but a 1,500-line god function |
| **Performance**  | **5/10** | Basic algorithms, underuse of context |
| **Consistency**   | **5/10** | Layer-by-layer development without specs |
| **Security**     | **2/10** | `.env` with a committed Stripe secret (critical) |
| **Documentation**| **7/10** | Good, but no specs + incomplete error detection |
| **Correctness**   | **3/10** | Race condition, path traversal and several bugs |

What is interesting here, more than the scores, which are only relative indicators for comparison, is of course the full set of points raised to improve the application, and the fact that the audit fairly faithfully reflects the subjective assessment of the author (on correctness in particular) and mine (on architecture, security and performance).

## A living model, far from frozen.

Unsurprisingly, the reports produced are generally very close to my subjective evaluation, while being more exhaustive and uniform than what I can produce. But it still happens quite often that points that jump out at me, such as strong coupling, are missing from the evaluation: the importance of such a point, the way to characterize it and its weight must then be defined.

The axes themselves are also still under consideration: maintainability, for example, is currently a function of architecture, documentation and consistency. But perhaps it deserves an axis of its own.

Same for testability: code can have an excellent architecture and good documentation, while remaining hard to test.
Should it get its own axis? Be folded into maintainability?

Beyond static code analysis, analyzing its dynamics, especially through the commit history, remains a major undertaking. That is why I am currently developing vview (Versioned View), an integrated tool designed to extract key information about the lifecycle of a repository. I will tell you more about it in a dedicated upcoming article.

This model is constantly evolving. It feeds on the analysis of real repositories to identify its limits, refine itself and gradually gain robustness.

## Conclusion

After three decades of writing and maintaining code, it is fascinating (and a bit frustrating) to see that our industry standard remains: "A senior developer looks at the repository and senses that something is off."

Granted, the exponential complexity of our ecosystem makes any attempt at universal measurement almost Sisyphean. But measuring nothing means accepting that code becomes a black box. I refuse that fate.

Your project works, but nobody dares touch it anymore? Now is the time to find out. Send me your repository: I will run a free audit along these 6 axes. If your repository is public on GitHub, [Kwalitai](https://kwalitai.com) already gives you a free first score out of 100. Your code will help me test the model on real-world cases, and you will leave with a concrete list of risks and improvements.


[^1]: Existing models and frameworks do not all measure the same thing: DORA targets delivery performance, CMMI process maturity, CVSS the severity of vulnerabilities, while SQuaRE, CISQ, McCall or FURPS+ offer grids more directly tied to software quality.

[^2]: Scoring is assisted by an LLM driven by a set of business rules, specialized agents and audit templates. The evolving scale and the use of a model raise a reproducibility problem very similar to that of two ISO auditors who may not give the same score. What matters is not the absolute score, but the full set of improvement points raised. The detailed grid will be published with the scores once the model has stabilized.
