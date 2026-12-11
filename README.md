# Coding agents on open-weight models — method, config and a worked example

*[Castellano](LEEME.md)*

> **Dónde está todo hoy: [`ESTADO.md`](ESTADO.md)** — qué está trabado, qué hace falta decidir.

How to run a large project with coding agents (OpenCode) on 27B–30B open-weight models served
by [ColabHive](https://colabhive.com) — or by your own vLLM or Ollama. This repository is what
we learned doing it for real: the method, the complete OpenCode configuration for a three-model
team, the scripts, and a worked example that keeps everything that went wrong in plain sight.

The documents are written in Spanish. This page is the English entry point; the product
documentation is at [docs.colabhive.com/guides/agents](https://docs.colabhive.com/guides/agents).

## Five minutes: one model in OpenCode

```bash
pip install -U colabhive
export COLABHIVE_API_KEY=hive_...   # create one at console.colabhive.com → Settings → API keys
colabhive agents init               # picks a model, proves it with a real tool call, writes the config
opencode
```

`colabhive agents init` adds a ColabHive provider to your existing `opencode.json` and leaves
the rest of the file alone (it keeps a timestamped backup). `colabhive agents doctor` checks the
result. Step by step: [Quickstart](https://docs.colabhive.com/guides/agents/quickstart).

## The full team

One model is enough to try it. For a real project, split the work by what each model is good at —
the deciding factor is not a benchmark but **whether the model acts or deliberates**:

| OpenCode role | Model | Why |
|---|---|---|
| `plan` | Qwen3.8-27B FP8 | a thinking model, like `reviewer`: the role reads before it splits |
| `build`, `tester` | Qwen3-Coder-30B-A3B | instruct model: calls tools instead of deliberating |
| `reviewer` | Qwen3.8-27B FP8 | a thinking model — deliberation helps when reading a diff |
| `explore`, titles, summaries | gpt-oss-20b | puts its reasoning in the `reasoning` field, so the answer comes out clean |

> **⊘ The "Why" column is not a result.** Our own experiment on this exact question —
> which model belongs in which role — is recorded as **undecidable**:
> [`experimentos/modelos-por-papel.md`](experimentos/modelos-por-papel.md) measured a
> **36.5% false-positive rate between two runs of the *same* model**, so a difference
> between two different models cannot be attributed. The assignments above are informed
> guesses plus one thing that *is* measured: where each model puts its reasoning
> (`colabhive/scripts/medir_razonamiento.py`). Until the comparator is fixed, read this
> table as configuration, not as evidence. It said `plan` was gpt-oss-20b until
> 2026-12-01, when cross-checking it against the config showed it had been wrong about
> the model — not just the reason — for an unknown length of time.

Install it with [`colabhive/README.md`](colabhive/README.md): API key, the config in
[`colabhive/config/opencode.json`](colabhive/config/opencode.json), the prompts, and the `oc`
shortcut (`oc --status`, `oc --warm`). **Pick one path or the other**: the five-minute path merges
into your `opencode.json`; the full-team path replaces it with a symlink to this repository's
file (your previous one is kept as `.bak`). More on choosing roles:
[Choosing a model team](https://docs.colabhive.com/guides/agents/model-team).

## The method, in three lines

> A human (or a large model) breaks the project down. The agent executes one task at a time.
> No task is done because the agent says so: a command decides.
> Retrying is cheap: launch several in parallel and discard the ones that went wrong.

**Who writes the tests: the architect.** The large model writes each task's acceptance tests
before launch, and a machine validates that oracle; the small model only implements against them
(the TA arm, [METODO.md §P2](METODO.md)). That is the measured method — the small model writing
its own tests is retired. The entry point is `scripts/correr-todo.sh`: by default it runs the TA
path with `scripts/ta-tarea.sh`, task by task in plan order, and its first output line says so;
`METODO_TESTS=autor-chico` brings back the retired path (tests → tasks → integrate, stage by stage)
to reproduce old measurements.

On the default TA path each task runs in an isolated copy and its verdict is mechanical: the
architect's test is hash-protected, the whole suite must pass, and only the task's files may change
(`scripts/_ta_implementar.sh`). The retired path (`METODO_TESTS=autor-chico`) runs each task in its
own git worktree and the project's `scripts/gate.sh` gives the verdict. That gate checks eight things: that the tests and the gate itself were not touched, that the
suite passes *and ran at least one test*, that only the declared files changed, hygiene including
suppressed signals, that **reverting the implementation makes the task's own tests fail**, and — on the
trunk only — architectural fitness plus a held-out suite no agent has seen. Template:
[`plantillas/gate.sh`](plantillas/gate.sh): three lines to adapt in it, plus two functions in `scripts/correr-suite.sh` — the ones that know your test runner, and the ones a new stack breaks. The runner runs the gate after the agent has finished and decides on its exit
code, never on what the agent wrote: in our logs, an agent reported "GATE VERDE" (green) after seeing
the gate fail three times. The method, in English:
[The agent task method](https://docs.colabhive.com/concepts/agent-task-method).

## What to expect: the worked example

[`ejemplo-pacman/`](ejemplo-pacman/) is a terminal Pac-Man built this way, with its plan, 19 tasks,
the gate, 103 tests and a log of every run ([`BITACORA.md`](ejemplo-pacman/BITACORA.md)):

- **First round, 0 of 4 green on the first attempt.** The tasks asked for code and its tests in one
  step, one contradicted the map, and a thinking model used as the executor wrote 300+ lines of
  deliberation without touching a file. Most tasks ended up done by hand.
- **The game passed every test and was bad to play.** What the plan could not verify by command
  (several ghosts, smooth controls) never made it into a task.
- **Second round, 3 of 4 green on the first attempt**, after naming the required tests in each task,
  making contracts explicit and declaring the human check. Playing it still found five bugs, all in
  code that had no tests; a fake screen now tests the game loop.

Your first tasks will likely fail too. The lesson of the example is that when fewer than 30% of
the tasks pass on the first attempt, the problem is the plan, not the model.

## Files

| File | What it answers |
|---|---|
| [EMPEZAR.md](EMPEZAR.md) | From zero to the first task run by an agent |
| [PRUEBAS.md](PRUEBAS.md) | Who verifies the verifiers: the failure class that bit us ten times, and the method's own test suite |
| [MEDICION.md](MEDICION.md) | Validating the instrument: the measurement that runs clean and measures something else. Eight questions before you run |
| [METODO.md](METODO.md) | Principles, roles, the gate's eight checks, integration, how to run and what to measure |
| [DESCOMPOSICION.md](DESCOMPOSICION.md) | How to break a big project into tasks a 30B model can execute |
| [HUMANO.md](HUMANO.md) | The human role: what we decide, approve and judge — and how to intervene little |
| [PIPELINE.md](PIPELINE.md) | The other half: architect, pre-deploy (G4) and deploy (G5) |
| [INVESTIGACION.md](INVESTIGACION.md) | What the published record says, what to steal, and where this method is exposed |
| [experimentos/](experimentos/) | What we measured and what we still do not know. Run: architect-written tests (TA) beat the method and a minimal harness, 7/10 vs 5/10 (2026-12-08). Pending: two blocked designs |
| [INFRAESTRUCTURA.md](INFRAESTRUCTURA.md) | Models, context windows, prefix caching, parallelism, traps |
| [OPENCODE.md](OPENCODE.md) | The OpenCode configuration, field by field, and cold starts |
| [colabhive/](colabhive/) | Config, prompts, setup and measurement scripts, dated measurements |
| [plantillas/](plantillas/) | Templates: brief, plan, task, review checklist, gate, architecture check, pre-deploy, deploy |
| [scripts/](scripts/) | `planificar.sh` (G0, self-correcting), `validar-plan.py`, `cobertura.py`, `correr-todo.sh` (the whole plan, the entry point), `correr-plan.sh` (the stages), `integrar.sh` (merge into the trunk, gate per merge), `mutar.py` (diff-scoped mutation), `cocambio.py` (co-change vs declared structure), `estado.sh`, `comparar-modelos.sh` |
| [AGENTS.md](AGENTS.md) | Rules the agent reads on its own |

## Without ColabHive

The method does not change; the provider does. Point OpenCode at any OpenAI-compatible server
(vLLM, Ollama) — see [INFRAESTRUCTURA.md §6](INFRAESTRUCTURA.md). The one requirement is that the
server has **tool calling enabled** for the model.

## License

[MIT](LICENSE).
