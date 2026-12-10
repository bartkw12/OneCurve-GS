# How this project used AI

This is the full account behind the README's short section. The report's statement on AI use summarises the same facts. Its final wording follows ECE 701's policy, as confirmed with the supervisor.

## Who did what

| | The author (Bart) | AI tools |
|---|---|---|
| Research direction and hypotheses | chose the direction (2026-10-17) and the hypotheses H1–H4; approved each revision | proposed options, audited rung ladder and draft hypotheses |
| Plans and pre-registration | approved every plan and every set of readings before any code or run, drove plan direction and formulation | drafted the plans and checked each against the code ("step 0") |
| Code | reviewed the changes and committed everything (rule 1: the AI never commits or pushes) | Claude Code wrote the new options in the trainer, the new modules, the analysis scripts and their checks |
| Runs | launched every batch (`/run-batch`), kept the PC awake, decided what to run and when | pre-flight checks, smoke tests, time estimates |
| Analysis and interpretation | read every result and made every call that followed (adopt or not, what to run next) | ran the analysis scripts, drafted the results documents and the log entries from the run outputs |
| Writing | the report | outlines, tables, figures and drafts of documents for him to edit |

Tools:
- **Claude Code (Anthropic):** the coding agent, working in the repository in VS Code.
- **Claude (Anthropic), the chat app:** some milestone plans, and the project logo.
- **ChatGPT:** an early idea, a compact monotone curve. It was judged "a good first experiment but too thin for the whole project" (log, 2026-10-17).

## The workflow for each experiment

1. **Plan.** A plan document sets out the design, the flags, the readings with their decision rules, and the limits stated before any result.
2. **Step 0, checked against the code.** Claude Code reads the plan against the actual code and lists what cannot run as written. Bart decides each fix.
3. **Pre-registration.** The readings, and any predictions, are written into the research log and committed before any code or run exists.
4. **Code behind a flag.** Every new behaviour is a command-line option whose default reproduces the official code. Unit tests, a regression check of the default path, a CUDA check of any new GPU operation, and a 300-step smoke run come before any batch.
5. **The batch.** Bart launches it. The runner is resumable and records every run in the root's `runs.csv`.
6. **Analysis with checks built in.** The scripts stop if any run used the wrong data, flags, seed or step count. Each has a self-test that must give zero effects. Each refuses to overwrite a finished summary.
7. **Report.** A results document and a log entry, with every number taken from the outputs. Then the outputs are protected.

## Guardrails

- **`CLAUDE.md`** holds the project rules, loaded into every Claude Code session:
  - never commit, push or switch branches;
  - ask before any job over 30 minutes;
  - keep the baseline reproducible;
  - log after every change;
  - report honestly (an effect is real only above 2× seed noise; never guess a number);
  - leave finished results alone;
  - when a document disagrees with the code, trust the code and log the discrepancy.
- **Skills:** `/log-experiment` (writes a log entry from the run outputs) and `/run-batch` (pre-flight checks, launch, summary; started only by Bart).
- **A Stop hook** reminds the agent to log after changes.
- **`examples/protected.py`** lists every finished output folder, and the analysis scripts refuse to write into them. The editor's permission settings make any AI edit there ask first.
- **Only Bart commits.** Every change passed through his review.

## The upstream code audit

Claude Code read the official code against the paper and found 14 differences ([`repo_vs_paper.md`](repo_vs_paper.md)). They are described as differences, not as bugs. These shaped the experiments:

| What the code does | Why it mattered | What was done |
|---|---|---|
| The pseudo-target is not detached, so the bright-image loss also trains the curve, the bias network and the colour basis | The official option to detach it also froze the colour basis: two effects confounded | Rung 0.5's 2×2 separated them. Detaching the curve explains 85–100% of the gain where the gain is real |
| The seed is hard-coded to 42 | "Repeated" runs differed only by GPU nondeterminism (up to about 1 dB) | A `--seed` flag; seeds 0–2; effects in units of seed noise |
| Monotonicity is never enforced, and the curve lookup truncates | A non-monotone curve could flip dark and bright | Rung 0 measured it (the curves were monotone anyway). Rung 2's F is monotone by construction and interpolates |
| The gamma prior clamps its input at 1e-3 | Black is lifted to 0.30–0.64 | Rung 2 has F(0) = 0 |
| The CDF weight is 0.5 (the paper says 0.1); the bright-image loss weighs 0.5; the colour roles are reversed | The method description must follow the code | Documented for the report's method section |
| Some CUDA operations (`torch.exp2`) fail in this PyTorch build | Not a code difference, an environment trap | Replaced, and every new GPU operation was tested on CUDA first |

## What went wrong and was caught

The log keeps every correction as a new entry; old entries are never edited. In date order:

- **Plans that could not run as written, caught at step 0:**
  - M6: zone weights fixed at s_init, and the harm signal restricted to the decision scenes;
  - M6b: the anchored targets also shifted the average target, so a tied-curve control was added before any run;
  - E7/E8: four fixes and tighter readings;
  - A4/E10: a review of 11 findings, including that Zero-DCE's output is too dark.
- **Wrong explanations, corrected:**
  - **2026-11-16:** the deep-shadow lift had been attributed to the equalisation target. A figure showed it comes from the shape prior.
  - **2026-11-25:** a note had called the colour channel of F's target an open question; `losses.py` answers it.
- **Wrong advice:** on 2026-12-04 the agent advised git-ignoring E8's `long50k/` folder. Later that day the advice was reversed, because the folder holds only small text outputs that belong in the record.
- **Wrong values, corrected:**
  - **2026-12-05:** one line of R2-PH's five-scene values in `E8_results.md`.
  - **2026-12-09:** the head-start effect had been written "+0.44 dB", a double rounding of +0.4349.
- **A check not run as specified:** V1's test 3 (hashing the source runs before and after rendering) was not run as written. A weaker check replaced it, and `V1_figures.md` says so.
- **Doc against code:** on 2026-12-08, `average_results.md` claimed per-run files that were not in its folder. They were copied in, and every cell was recomputed.
- **During the final write-up (2026-12-09):**
  - a first figure of parameters against quality was unreadable and was redrawn;
  - a reference count was written as 26 instead of 25;
  - a fresh-clone test folder was deleted before a difference in it was inspected. It was re-cloned to find the cause, which turned out not to be the one first guessed.

## What the AI did not do

- It did not choose the research question or decide any verdict. Verdicts follow the decision rules logged before each run.
- It did not run training without Bart's go-ahead, and it never committed.
- It did not write the report's analysis or conclusions. Bart writes the report from these outputs.
