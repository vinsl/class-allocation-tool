# Classeur

**Balanced class lists for schools, in minutes instead of days. The decision stays with the teachers.**

[Brochure (FR / EN)](https://vinsl.github.io/class-allocation-tool/) · [Runnable engine](engine-demo/) · [Algorithm](docs/allocation-algorithm.md) · [Contact](#contact)

![CI](https://github.com/vinsl/class-allocation-tool/actions/workflows/ci.yml/badge.svg)

---

## In one paragraph

Every year, teachers at **Lycée Condorcet Sydney**, the French international school in Sydney, built next year's classes by hand. They had to balance academic level, behaviour, gender, language support, learning plans, friendships and the pairs that must be kept apart. I worked there part-time during my double degree. I scoped the problem with the school's management, modelled it as an optimisation problem, and shipped a web app that now runs **on the school's own server**. Staff upload the spreadsheet they already use, adjust the priorities, and download an Excel proposal to review and change.

| | |
|---|---|
| **~500 students** | placed by the leadership team with Classeur for the 2026/27 school year |
| **98%** | average share of constraints satisfied over all the allocations the school kept, as measured by the tool's own summary |
| **~50 hours** | of teacher time saved this year (estimate) |
| **1,300 students** | the full school, which the tool was designed to cover |

I am now offering Classeur to other schools in the AEFE network (French schools abroad).

## Why it works for a school

- **Nobody has to change how they work.** The input is the spreadsheet teachers already filled in. The output is an Excel workbook, not a dashboard to learn.
- **It explains its proposal.** Every class comes with its statistics. Every request that could not be met (*"Léa is not with any of the friends she named"*) is listed so a person can make the call.
- **The school's priorities, not mine.** Each criterion has a weight that leadership can change. Pairs to keep apart and classes a student must avoid are honoured before anything else.
- **The data never leaves the school.** No cloud, no account, no third party. That matters when the data describes children.

<p align="center">
  <img src="demo/app-configuration.png" width="640" alt="Classeur configuration screen: upload the cohort, choose weights, set the number of classes and their type">
</p>

<details>
<summary>More screenshots: input template and output workbook</summary>

**Input:** the spreadsheet staff already use (anonymised).
![Input template with one row per student: scores, behaviour, plans, WITH and WITHOUT columns](demo/input-template.png)

**Output:** class-level statistics, then how relationships were handled.
![Output statistics per class: size, gender split, average scores, individual plans](demo/output-class-stats.png)
![Output relationship checks per class: WITH and WITHOUT satisfaction, dominant previous class](demo/output-relationships.png)

**Walkthrough video (50 s):** [demo/walkthrough.mp4](demo/walkthrough.mp4)
</details>

## Knowing when not to use an LLM

I am applying for AI engineering roles, so this choice is worth explaining. Classeur deliberately contains **no generative AI**.

- **Explainability.** A head teacher must be able to tell a parent *why* a child is in a class. A weighted cost function can answer that question; a language model's output cannot.
- **Reproducibility.** The same file and the same seed give the same classes. That is a requirement when several people review a proposal over several days.
- **Privacy.** Sending a cohort's behaviour scores and learning plans to an external API was not acceptable, and a local model would add operational weight for no gain.
- **Fit.** This is a constrained combinatorial problem with a clear objective. A search-based optimiser is the right tool, and it runs in seconds on a school PC.

**How AI was used to build it.** I designed the model and wrote the first working algorithm myself. I then used AI assistants to help optimise it. The public engine in [`engine-demo/`](engine-demo/) was written with Claude Code from my specification.

## How it works

```mermaid
flowchart LR
    A[Cohort spreadsheet] --> B[Validate & resolve names]
    B --> C[Greedy build<br/>hardest students first]
    C --> D[Local search<br/>moves & swaps]
    D --> E{Best of N<br/>attempts}
    E --> F[Integrity checks]
    F --> G[Excel workbook<br/>for human review]
```

1. **Read and clean.** Names typed by different teachers are matched while ignoring accents, case and word order ("Dubois Léa" = "Léa Dubois"). Requests that cannot be matched are reported, never guessed.
2. **Score.** An allocation's cost is a weighted sum of about twenty criteria. Examples: class averages versus the cohort average, gender split, spread of learning plans and of students needing more behavioural support, friends together, incompatible pairs apart, and no class dominated by one former class.
3. **Search.** A greedy build places the most constrained students first. A local search then moves and swaps students while the cost decreases, and the best of several randomised attempts is kept.
4. **Check.** Before export, every student must be placed exactly once, class sizes must differ by at most one, and no forbidden placement may remain.
5. **Hand over.** Excel workbook: a summary of what was satisfied, one sheet per class, and a list of points to review.

Details: [algorithm](docs/allocation-algorithm.md) · [parameters and weights](docs/parameters-and-weights.md) · [architecture](docs/technical-overview.md)

## Try the engine

The production code belongs to the deployment and stays private. [`engine-demo/`](engine-demo/) is a smaller, rewritten version of the same approach that you can run on synthetic data:

```bash
cd engine-demo
pip install -e .
python -m classeur demo            # 100 synthetic students → allocation.xlsx
```

```text
check                           random    classeur
Friend request (WITH)           38/87       87/87
Kept apart (WITHOUT)             6/9         9/9
Forbidden class                  5/6         6/6
...
overall                          55.6%      100.0%
```

Over 10 synthetic cohorts, a random deal satisfies **60%** of checks and Classeur **99%** (`python scripts/benchmark.py`). Real cohorts are messier than synthetic ones, which is why the production figure is 98%.

## Engineering notes

| | |
|---|---|
| **Stack** | Python, Flask, pandas, openpyxl; Bootstrap and JavaScript front end; runs on the school's own server, started from a Windows launcher |
| **Long runs** | Optimisation runs in a background worker. The browser polls progress and can stop the run cleanly between attempts |
| **Safety** | Hard rules are enforced at every step *and* re-checked before export. Bad input fails with a message staff can act on |
| **Delivery** | Scoped with the leadership team, deployed on site, handed over with documentation for non-technical users |
| **Demo engine** | Typed Python, 17 tests, ruff, CI on 3.10–3.13. The cost is computed class by class, so a move re-scores two classes instead of the whole allocation |

**What I would change next:** record the random seed in every production run, add a criterion-by-criterion view in the interface, and turn the per-school column mapping into configuration instead of code.

## Repository

```text
README.md            this page
index.html           the brochure for schools (GitHub Pages, FR/EN)
docs/                algorithm, parameters and architecture of the production engine
engine-demo/         public re-implementation: package, tests, benchmark
demo/                screenshots, walkthrough video, sample workbooks (synthetic)
```

All student data shown here is anonymised or synthetic.

## Contact

**Vincent Lucas** · [vincentselucas@gmail.com](mailto:vincentselucas@gmail.com) · [LinkedIn](https://www.linkedin.com/in/vincent-lucas-483b29295/)

© 2026 Vincent Lucas. See [LICENSE](LICENSE).
