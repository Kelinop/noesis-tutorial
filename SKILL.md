---
name: noesis-tutorial
description: Use only when the user asks for a complete, no-build HTML learning page (technical tutorial, concept study page, learning notes, or exam-point review). Conversational "explain X" / Q&A / "tell me about X" requests do NOT trigger this skill; answer them directly.
---

# noesis-tutorial

## Purpose

Create complete, runnable HTML learning pages that explain why an idea is needed, how it works, where its model breaks, and what the learner can subsequently predict or do. **Write in the language of the user's request.** Produce a designed engineering knowledge product, not a textbook dump, Markdown-to-HTML conversion, or generic summary.

## When NOT to Use

**Default to chat; make the page the exception.** A direct answer must satisfy any request that does not positively authorize a learning page. When the medium is ambiguous, answer briefly and offer once: “需要我把这个整理成 HTML 学习页面吗？” Only an explicit yes starts this workflow. Explicit invocation counts as authorization unless another output format conflicts.

Every case below answers in chat unless the user explicitly asks for an HTML page; an explicit **Cheatsheet** request counts as a page request. A positive page request must also fit this skill's teaching scope: a topic with no mechanism, example, misconception, or boundary to develop stays a chat answer, and a change to an existing page or plan is a direct edit rather than a workflow rerun.

### A. Chat-mode Q&A — no deliverable requested

The frontmatter description already keeps ordinary explain-X / Q&A questions out. Once the skill is loaded, it still hands back when:

- the user needs an immediate answer rather than an artifact to keep, reuse, print, or share;
- the subject is not a technical or learning topic.

### B. Another output format is requested or implied

- The user names Markdown, slides, PDF, Word, notebook, mind map, Feishu, Notion, or another format, or asks for an article, summary, or study note without web-page intent — use that format, and Markdown in chat unless HTML is subsequently confirmed.
- The artifact is not a teaching page (marketing, dashboard, portfolio, plain article), or the user wants an attractive HTML style without this technical-editorial language — build directly in a suitable style unless the learning-page fit is genuine.

### C. Non-teaching work

- Coding, debugging, review, refactoring, tests, implementation, analysis, scaffolding, tooling, Git / DevOps, or architecture proposals do not activate the skill merely because explanation is involved.

## Teaching Architecture

### Build three levels of explanation

1. **Page arc:** why this topic matters and what understanding it closes; Step 2 gives its shape.
2. **Concept map:** core concepts, prerequisite dependencies, symbols, and likely misconceptions.
3. **Local explanation:** the teaching beats each core concept actually needs.

Prefer this engineering sequence when applicable: **original problem → constraints / pressure → limited alternatives → working model → mechanism with a concrete worked input → tradeoff → formal definition → system consequence**. Do not force every beat onto every concept.

Adapt causality to the subject instead of inventing engineering history:

- **Engineering:** constraints, failed alternatives, tradeoffs, system effects.
- **Science:** observations, anomalies, consistency requirements, predictions, domains of validity.
- **Mathematics:** representational difficulty, invariants, formalization, counterexamples.
- **Procedures / mechanisms:** inputs, states, transitions, outputs, failure modes.

Use a minimal working definition early when later reasoning depends on it; refine it into a formal definition after intuition. Never delay indispensable terminology merely to obey “definition last.”

### Make the model usable, and teach where it breaks

A model earns its place by making the content easier to reason about, not by being memorable. Test it the way a learner will use it: state it, predict an ordinary case with it, then push it to a boundary or counterexample where it stops working, and either revise it or declare the limit. The breaking point is part of the lesson — it tells the learner which part of the model to trust and when to stop trusting it.

Give the learner at least one action per complete teaching arc: predict an output, choose a mechanism, diagnose an error, or solve a small transfer problem. Do not append mechanical exercises to every section.

Every analogy needs its breaking point.

### Exam-point overlay

Keep the teaching base and overlay exam requirements. For each relevant exam point, include as applicable:

1. **Positioning:** question type, skill demanded, and score weight only when supported by a reliable source. For interviews, describe the assessed skill rather than inventing a weight.
2. **Mechanism and derivation:** trace state changes with concrete input, including the steps on which credit depends.
3. **Misconceptions and traps:** explain why the error is attractive and how to detect it.
4. **Verification and technique:** show a check, efficient method, or mnemonic without replacing understanding.
5. **Connections:** show how the point combines with others.

The end-of-page list is an index, not the lesson. Avoid promises such as “guaranteed full marks” or “free points.”

## Visual Language

Read `references/visual-language.md` before writing CSS. It is the sole visual authority for the aesthetic identity, Invariants, layered form-selection logic, diagram construction, typography, composition, and aesthetic review. Two companions serve it:

- `references/base-skeleton.css` — tokens, board, rails, plate mounting, table / code / review shells, hard-stop textures, and recomposition. Copy its contents into the page's own `<style>`; never `<link>` it. It is a skeleton, not a component library.
- `references/components.md` — which component to choose, which plane and anchor it takes, and when not to use it.

Construct a visual thesis from the learning arc, then construct forms from information relations. Treat 20° geometry, production marks, mounting, breakpoints, and component vocabulary as guided defaults within that system, not quotas. Read only the example closest in **mode + content relation + temperament**:

- `references/example-kmp.html` — exam-dense, blueprint-led.
- `references/example-maxwell-equations.html` — historical arc, poster-led.
- `references/example-photoelectric-effect.html` — threshold mechanism, instrument-led.
- `references/example-prisoners-dilemma.html` — model-and-threshold, matrix-led.

Examples demonstrate possibilities; they never override written Invariants. When an example and a reference disagree, reconcile them deliberately — fix the reference or the example — rather than leaving both in place.

## Creation Workflow

### Step 0: Establish the learning contract

Infer and record in `plan-<topic>.md`:

```text
学习者 / 先修知识 / 可观察学习结果 / 语言 / 范围与省略 / 模式
核心概念与依赖 / 可能误解 / 普通例 / 边界或失败例 / 迁移任务
```

Ask only when an unresolved choice would materially change the deliverable. Otherwise state a reasonable assumption and proceed.

Select the mode contract. Teaching Architecture states the baseline; `baseline` below means the requirement as written there.

| Requirement | Teaching | Exam overlay | Cheatsheet |
|---|---|---|---|
| Essence model and boundary | baseline | baseline | one-sentence model + boundary |
| Page arc and causal explanation | baseline | required for tested concepts | compress; declare omitted depth |
| Concrete worked input | every core mechanism | every tested derivation | only high-risk or confusing items |
| Boundary / failure probe | baseline | per tested model | include when it prevents misuse |
| Learner action / transfer | baseline | baseline | optional self-check |
| Review index | recommended | required | may form the main body |

### Step 1: Research and build the evidence ledger

Verify before writing:

- Use specifications, official documentation, primary sources, or authoritative scholarship for mechanisms, history, quotations, and exam claims. Record versions when behavior is version-dependent.
- Keep an evidence ledger in the planning file: `claim / type / source or derivation / status / page treatment`.
- Distinguish **verified / derived / illustrative / contested / unverified**. Never present unverified material as fact or label illustrative data as measured.
- Treat user material as scope evidence, not automatic factual authority. Reconcile differences against versioned sources; explain consequential corrections or version differences.
- Narrow an over-broad topic only with a stated reason. Ask first if narrowing would change the user's goal.

Build the scoped knowledge checklist and map every item to a section or declare its omission. Keep the planning file as the resumable record for the ledger, causal arc, models, annotations, form-selection records, and consequential deviations. Retain it through review; do not automatically delete the only audit trail.

### Step 2: Construct the arc and dependency map

Write a 3–5 sentence page arc: difficulty or question → pressure or evidence → limited prior understanding → working model → consequence and boundary. Order concepts by dependency, inserting just-in-time definitions or prerequisite bridges where needed.

For multi-concept topics, give each core concept a local model rather than stretching one metaphor across the whole page.

### Step 3: Design and test the essence model（本质模型）

Use one or two low-jargon sentences that let the learner reason, not merely remember. Useful strategies include:

- **Physical intuition:** fixed-width two's complement as arithmetic on a finite clock, with overflow as wraparound within that model.
- **Constraint derivation:** show how a mechanism follows from explicit assumptions rather than calling it inevitable.
- **Appearance versus operation:** distinguish what a system appears to do from the state transition it actually performs.
- **Predictive compression:** choose the model that correctly predicts several cases with the fewest necessary ideas.

Write the model's domain and breaking point beside it on the page, and run the test Teaching Architecture requires. A memorable statement that predicts incorrectly fails.

### Step 4: Orchestrate semantics and aesthetics

Decide which sections the learning arc needs. For each section and consequential figure, open the selection record from visual-language §3.3 and fill its first three fields — reader question, primary operation, relation and evidence — before any styling; §3.2 fixes the operation vocabulary and the two-operation limit, and Step 5 completes the record. Add narrative state, intensity, and reading role only where they change material or composition. Then write the one-sentence visual thesis from §3.1 and determine the reading route, page roles, material transitions, and density rhythm before choosing components.

Ensure that substantive prose advances a mechanism, relation, constraint, prediction, boundary, or consequence. Exempt captions, transitions, scope notes, and genuine synthesis from mechanical “one insight per paragraph” accounting; remove repetition wherever it occurs.

Choose navigation from page length, structure, and lookup needs, not a section-count threshold. Decide splitting from learning goals and delivery intent, not line or figure counts.

### Step 5: Select forms and construct diagrams

Follow visual-language §3.3 and apply its candidate-comparison triggers, hard gates, selection order, and form budget there — it is the authority, not a summary to be restated here. Select by layer, not by component name: **reader operation → information relation and evidence → encoding family → container and rhetorical overlay**. Complete the rest of the record opened in Step 4: candidates when triggered, choice and rejection reasons, aesthetic or novelty gain, container and overlay, no-JS/narrow variant, validation question.

Then resolve the component through `references/components.md` §1–§2: choose the container, assign its plane by the reading work of the surface, and give it exactly one solid anchor.

For diagrammatic forms, write the diagram brief in visual-language §3.4 before markup, and verify spatial semantics before styling; no aesthetic gesture may alter scale, order, overlap, or direction.

After rendering, run the three post-render tests in visual-language §3.3; a figure that fails one is reselected, not restyled. Never add diagrams or colored grids merely to satisfy a variety quota.

### Step 6: Generate and revise incrementally

Write the scaffold, then complete and re-read one section at a time. Start the scaffold from `references/base-skeleton.css` and keep page-specific rules in a clearly separated local block. Before cross-section edits, inspect the affected concept, figure, and anchor dependencies. Resume from the planning file and the first incomplete section after interruption. Rebuild only when corruption or a foundational model error makes repair less reliable.

## Editorial Standards

- Prefer precise verbs, explicit state changes, earned causal connectives, and qualifications tied to actual assumptions.
- Mark interpretation, analogy, and speculation as such, and give every claim the evidence status Step 1 defines. Use “always,” “inevitable,” “optimal,” “essence,” and “proven” only when their scope is demonstrated.
- Make parallel ideas grammatically parallel. Vary sentence length for emphasis without turning explanation into slogans.
- Introduce terminology once, reuse it consistently, and use bilingual labels only when they aid understanding.
- Make headings promise a defensible idea and captions reveal a relation. Remove hollow motivation, false profundity, tautology, and decorative rhetoric.
- Explain why code exists, why a simpler alternative is insufficient, and how its state changes. Keep examples compatible with the declared version.

## Large Document Strategy

Split at Step 4 only when at least two independently useful learning goals, complete arcs, or delivery contexts justify separate files. Honor an explicit single-file request unless it prevents a usable result; discuss that conflict before changing scope.

Keep each file self-contained in teaching logic, with its own model, closure, header, figure numbering, and production note. Use a `<kebab-case-topic>/` folder and descriptive kebab-case English filenames. Maintain series-level coverage and prerequisite order in the planning file. In the delivery response, list the recommended reading order, each file's scope, and declared omissions; do not force an index page or cross-file navigation.

## Output Contract

- Deliver single-file, no-build HTML beginning with `<!DOCTYPE html>`, with inline CSS and minimal inline JS only when interaction aids learning. Use `<kebab-case-topic>.html`, or the topic folder for a split series, and report the path(s).
- Use semantic HTML, the correct `lang`, a `<title>` in the page language, descriptive filenames, and a header that states title, discipline, and scope without inventing metadata.
- Preserve complete no-JS reading, keyboard operation, visible focus, responsive recomposition, and readable font fallbacks. Honor an offline request with local or bundled resources.
- Avoid runtime dependencies. Google Fonts is the default optional exception; do not describe a network-dependent page as offline-self-contained.
- Use visual-language defaults for breakpoints, mounting, production marks, and colophon. Complete the delivery checks rather than satisfying a component inventory.

## Verification

Verification is a procedure, not an assertion. `references/verify.py` is the required tool and needs no build step:

```bash
python3 references/verify.py <page>.html --shots <dir> --at <id> [<id> ...]
```

| Flag | Effect |
|---|---|
| *(none)* | static scan plus rendered audit at 1440px and 390px |
| `--static-only` | browser-free: structure, ids, anchors, single-file, material |
| `--widths 1440,390,320` | audited widths; add 320 for reflow |
| `--shots DIR` | full-page PNG per width |
| `--at ID ...` | viewport shots at those ids (needs an audited width ≥ 500px) |
| `--json` | machine-readable report |
| `--chrome PATH` | explicit Chrome/Chromium binary |

**Static checks** (Python standard library): `lang`, `<title>`, exactly one `<h1>`, heading order, duplicate ids, dead anchors and ARIA references, missing `alt`, external CSS or JS, inline `style` attributes, leaked internal vocabulary, SVG `viewBox` and declared SVG text size, figure/caption parity, and the §2.4 material bans — soft shadows, blur or `backdrop-filter`, `clip-path` combined with a border or shadow, continuous gradients, rounded cards.

**Rendered checks** (headless Chrome command line): horizontal overflow, text contrast at 4.5:1 / 3:1 against composited backgrounds, SVG text contrast against the marks painted behind it, text or SVG text below 11px, SVG text outside its `viewBox`, duplicate ids, dead anchors, missing `alt`, page script errors, and — as a warning — two stacked blocks sharing one plane (§3.8).

**Pass rule:** zero errors at every audited width, and every warning either fixed or recorded in the planning file with the reason it is acceptable. Errors are Invariant violations; warnings are signals that need a decision. If no Chrome is found, the rendered checks are skipped and reported as a warning — that is not a pass, so open the page in a browser and perform them by hand.

The tool cannot judge teaching quality, evidence, spatial semantics, or aesthetics, and it does not exercise interaction. After it passes, do the remainder by hand: read the page with JavaScript disabled, tab through every control for focus order and visible focus, check 200% zoom and font fallback, confirm that each complex diagram carries a visible long description, verify production-note values, proofread the language, and review the screenshots with the four-part review in visual-language §7.

Toolchain: Python standard library plus a headless Chrome binary. Never introduce a build step; if Node.js is ever unavoidable, use pnpm.

## Delivery Self-Check

Use four gates. Fix failures at their source instead of adding compensating decoration or repeating the same checklist. Gates A, B, and D need judgment; Gate C is mechanical first.

### Gate A — Learning and scope

Confirm the mode contract, which fixes whether an essence model and boundary are required, then the learner assumptions, dependency order, checklist-to-section mapping, declared omissions, and planned learner action. Verify that the page teaches rather than merely indexes its content.

### Gate B — Evidence and correctness

Confirm that consequential claims have an appropriate evidence status, historical and exam claims are traceable, constructed and measured data are distinguished, and code was actually run with expected outputs and relevant boundaries. Resolve contradictions between prose, figures, and interaction. For diagrams and charts, verify spatial semantics, units, baselines, scale transformations, uncertainty, data status, and provenance. No position, length, overlap, arrow, or color may imply a relation or precision unsupported by the evidence.

### Gate C — Artifact integrity

`verify.py` reports zero errors at every audited width, and every warning is fixed or recorded in the planning file. Then complete the manual checks listed under Verification, and confirm that two-dimensional scrolling stays confined to content that genuinely requires it.

### Gate D — Visual and semantic validity

The tool enforces §2.2 contrast and §2.4 material honesty mechanically; confirm the remaining Invariants by reading the rendered page. Confirm the selection chain for primary forms: reader question, primary operation, relation and evidence, triggered candidate comparison, and no-JS/narrow variant. Check that one primary form owns each learning turn and no second form repeats the same relation, that each component resolves as components.md §2 requires, and that every plane-collision warning from `verify.py` was fixed or recorded. Confirm that aesthetic effect and novelty were weighed as positive criteria after hard gates, not used as decorative excuses. For diagrammatic forms, run the read-off, false-inference, boundary, label-recovery, scientific-integrity, and accessibility checks from visual-language §3.4. Then inspect the rendered page with the four-part aesthetic review in visual-language §7: the visual thesis is visible, the main learning turn owns the strongest gesture as §3.5 requires, each consequential form reveals its relation, and narrow screens preserve the reading route. Record consequential deviations in the planning file (Step 1).
