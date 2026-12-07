# DevCadence

An AI collaboration protocol for sessions that never start cold.

Every `/devcadence standup`, `pair`, `review`, or `checkout` is context-aware,
repeatable, and tracked. The agent knows what you worked on last time, which
project you're in, and how you like to work — including your preferred persona.

```mermaid
flowchart LR
  huddle-->standup
  huddle-->pair
  standup-->pair
  pair-->review
  review-->checkout
  standup-->checkout
  pair-->checkout
```

Huddle is standalone (ideate anytime). The rest form a chain — each mode reads
the previous session's log so nothing gets lost.

## Modes at a glance

| Mode | What it does |
|------|-------------|
| **setup** | One-time project bootstrap. Asks for role, SME, git control, log path — wires everything. |
| **standup** | Plan today in 30 seconds. Creates tickets, scans global logs for context you'd forgotten. |
| **pair** | Deep work with caveman compression (~55% fewer tokens). Agent answers, reviews, refactors — terse. |
| **review** | Check code against ticket AC. Approve or request changes. Auto-updates progress. |
| **checkout** | Wrap up session. Write log, update progress, estimate remaining. Save state for next time. |
| **huddle** | Free-form ideation with wizard + persona mapping. Global flag makes ideas surface in every future session. |
| **/devcadence mode <role>** | Switch the agent's brain: `/devcadence mode pm` makes it think like a PM. Stackable with caveman. |

## What makes DevCadence different

**Caveman mode** — token compression for pair/review. Fragments instead of
sentences. Same information, ~55% less tokens. Available in lite, full, ultra,
and wenyan variants.

**Pragmatic mode** — smallest complete change, on by default. A six-rung ladder
(does it need to exist → already in the repo → stdlib → dependency → one line →
minimum), never cutting acceptance criteria, validation, security or
accessibility. `/devcadence pragmatic lite|full|ultra|off`. Review stays at lite.

**Pace mode** — short turns when you are tired, detail when you ask. `auto`
resolves `compact` (hands-on, ≤5 lines, command first), `pingpong` (one topic,
one question) or `deep`. Signals: 3 short replies, 12 turns, 45 minutes, or an
explicit "explicame". Optional schedule windows; compact never hides a decision
or a security warning.

```mermaid
flowchart TD
  A[Next turn] --> B{Explicit pin?}
  B -- yes --> Z[Use it]
  B -- no --> C{Signal?}
  C -- explicame --> D[deep]
  C -- cansado / 3 short turns --> E[compact]
  C -- none --> F{Fatigue? 12 turns / 45 min}
  F -- yes --> E
  F -- no --> G{Schedule window?}
  G -- yes --> H[window level]
  G -- no --> I[paceDefault: deep]
```

**Global huddle logs** — tag a huddle as `global: true` and its ideas get
scanned on every mode start. No more "I had an idea last week and forgot."

**Behavioral observations** — the agent tracks your patterns across sessions
(priority: conciseness, asks about tests, likes async first). Observations
stack and influence how the agent communicates.

**Persona roles** — 5 built-in personas (dev-lead, pm, backend, frontend,
devops) that change system prompts. Switch with `/devcadence mode backend`.
Each role brings different priorities: PM focuses on user stories, backend
hits DB schemas and data flow.

**Instant repo SME** — `/devcadence new-sme` generates a repo expert memo in
~1000 tokens. Quick mode uses rg+tree, full mode adds repomix + graphify.

**Peer sessions** — `/devcadence peer add backend` registers another opencode
project under an alias, with a local SME and its `progress.json` as read-only
context. Then *"preguntale al backend cuánto estima el endpoint y que lo deje en
cola"* sends a scoped request through its session. Read-only on the peer, 4-turn
budget, no auto-replies.

## Inspirations and credits

DevCadence adapts ideas from other agent skills and writes its own prompt text. No source code is vendored, so a bug here is ours, not upstream's. If a mode saves you time, go star the original:

| Influence | What it is | How DevCadence uses it | License |
|-----------|------------|------------------------|---------|
| [Caveman](https://github.com/JuliusBrussee/caveman) (Julius Brussee) | Agent voice that cuts output tokens: answer first, one idea per sentence, code verbatim, meaning never dropped. | `cavemanMode` (`off/lite/full/ultra`) compresses style in pair and review. The rules are re-expressed for DevCadence; levels and session wiring are ours. | Apache-2.0 |
| [Ponytail](https://github.com/dietrichgebert/ponytail) (Dietrich Gebert) | Lazy senior dev: the smallest change that fully solves the task, with a ladder that starts at "does this need to exist?" | `pragmaticMode` (`off/lite/full/ultra`) applies the ladder to scope, protects ACs/security/validation, and pins review to lite. Inspired by the ideas, not a copy of its prompt. | MIT |
| [i-have-adhd](https://github.com/ayghri/i-have-adhd) | Output shaped for an ADHD reader: action first, numbered steps, state restated, no preamble or closers. | `paceMode` (`auto/compact/pingpong/deep`) resolves short, hands-on turns from signals, session fatigue and optional schedule windows. | MIT |

What we deliberately keep separate:

- **No code or prompt text is copied.** The ladder, levels and phrasing in `SKILL.md` are written for DevCadence's modes and ticket model.
- **Licenses stay upstream.** Caveman is Apache-2.0, Ponytail and i-have-adhd are MIT. DevCadence itself remains MIT; nothing above is relicensed or redistributed here.
- **Different defaults.** Ponytail is always-on there; DevCadence makes `pragmaticMode` configurable per project and exempts huddle. Caveman's proxy/input-shrinking rocks are not part of DevCadence — only the voice.

## Quick start

```bash
cd your-project
curl -sL https://raw.githubusercontent.com/amLiux/devcadence/main/install.sh | bash
```

Then open opencode and run `/devcadence setup`.

The installer writes:

```
.opencode/skills/devcadence/SKILL.md   # protocol
.opencode/commands/devcadence.md       # command + project config
scripts/                               # tickets.py, logs.py, progress.py, ...
SECURITY.md                            # template, only if you don't have one
```

Nothing else is required: the scripts behind `/devcadence` are query utilities
(`python3 scripts/progress.py` works immediately after install).

## For project leads

```bash
cd your-project
curl -sL https://raw.githubusercontent.com/amLiux/devcadence/main/install.sh | bash
opencode
/devcadence setup
```

The setup wizard asks for everything and wires it into
`.opencode/commands/devcadence.md` automatically. No manual config.

If you prefer to write it by hand, the config block looks like this:

```markdown
# .opencode/commands/devcadence.md
skill({ name: "devcadence" })

# Project Config
# - Log dir: ~/docs/my-project/
# - Progress: ~/docs/my-project/progress.json
# - Ticket format: MYPRJ-01
# - Modes: standup → pair → checkout (skip review)
```

**Extending with specialist commands** — keep `devcadence.md` pure; create
sibling commands that load domain SMEs:

```
.opencode/commands/
├── devcadence.md
├── hortus-migration.md    # skill({ name: "devcadence" }) + skill({ name: "hc-migrate" })
└── next-migration.md      # skill({ name: "devcadence" }) + skill({ name: "next-migrate" })
```

All commands share the same project config.

## Security

See [`SECURITY.md`](SECURITY.md) for the agent-readable security context, OWASP checklist, secrets handling rules, and a modifiable security blueprint.

## For contributors

```bash
git clone https://github.com/amLiux/devcadence.git
cd devcadence
uv sync --extra dev
uv run pytest tests/
```

To test the installer:

```bash
mkdir /tmp/test-project && cd /tmp/test-project
curl -sL https://raw.githubusercontent.com/amLiux/devcadence/main/install.sh | bash
ls .opencode/
```

```
devcadence/
├── skills/devcadence/SKILL.md   # Protocol definition (single source of truth)
├── commands/devcadence.md       # Base invocation command
├── scripts/                     # Query utilities (tickets, logs, progress, storage, ...)
├── tests/                       # Schema + installer validation
├── examples/                    # Example usage for different projects
├── install.sh                   # One-liner for any agent
├── update.sh                    # Update existing DevCadence installation
├── SECURITY.md                  # Agent-readable security context (template)
├── LICENSE                      # MIT
└── README.md
```

## Updating DevCadence

If you installed DevCadence a while ago, you can update to the latest version without losing your project config or logs:

```bash
cd your-project
curl -sL https://raw.githubusercontent.com/amLiux/devcadence/main/update.sh | bash
```

`update.sh` will:
- Pull the latest `SKILL.md` and command file
- Preserve your `# Project Config` block
- Pull the managed scripts in `scripts/` (tickets, logs, progress, storage, update, migrate, coder)
- Install `SECURITY.md` only if your project does not have one yet
- Show what changed

Your existing `progress.json`, `humanLog`, and `logs/` are untouched.

### Updating an install from before DC-41

The updater preserves your `# Project Config` block. If it still points at
`~/docs/devdock/` or uses the `dd-01` prefix (state inherited from the old
shipped template), `update.sh` prints a legacy-config warning and leaves the
block alone — it never rewrites a real project config. Run `/devcadence setup`
or edit the block to point at this project's log dir.

### Daily update check

To make sure you don't miss improvements, run a quick check at the start of your day:

```bash
# Manual check
bash -c 'curl -sL https://raw.githubusercontent.com/amLiux/devcadence/main/update.sh | bash'
```

Or add a daily cron job (macOS/Linux):

```bash
# Runs at 9am every day, logs to /tmp/devcadence-update.log
0 9 * * * cd /path/to/your-project && bash -c 'curl -sL https://raw.githubusercontent.com/amLiux/devcadence/main/update.sh' > /tmp/devcadence-update.log 2>&1
```

DevCadence is additive and backward-compatible: old logs without metadata still validate, and existing project configs keep working.

## Migrating between machines

When you switch computers, DevCadence can move a project's `progress.json` and `logs/` for you — no manual JSON copying.

Install the optional migration dependencies:

```bash
uv sync --extra migrate
```

On the source machine:

```bash
# Discover projects
python scripts/migrate.py discover

# Option A: serve directly over the network
python scripts/migrate.py export my-project --serve
# Copy the transfer code.

# Option B: export to an encrypted file (USB/cloud fallback)
python scripts/migrate.py export my-project -o my-project.dcm
# Save the printed decryption key.
```

On the new machine:

```bash
# Option A: import from the temporary source API
python scripts/migrate.py import <transfer-code> ~/docs/my-project/

# Option B: import from the encrypted file
python scripts/migrate.py import --file my-project.dcm --key <key> ~/docs/my-project/
```

Serve mode starts a temporary FastAPI endpoint on the source machine, serves the encrypted archive once, and shuts down. The transfer code contains the endpoint, auth token, and decryption key. The API never sees plaintext logs.

## License

MIT
