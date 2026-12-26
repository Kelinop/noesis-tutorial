# Components — 组件选择与描述

How to choose and describe a component. This file answers **"which component, on which plane, with which anchor, and when not to use it"**. It does not ship CSS: tokens, rails, plate mounting, and the shared shells live in `base-skeleton.css`; the visual authority is `visual-language.md`; the four examples show realizations.

Read `visual-language.md` §3.3 first: it fixes which layer competes during form selection. This file covers what comes after the encoding — container, plane, anchor, and overlay.

## 1. The chain

```text
读者问题 → 主要学习操作 → 信息关系与证据 → 编码族（§3.3）→ 容器 → 平面 + 锚点 → 修辞覆盖
```

Two rules make the chain usable:

- **A component is a container plus a plane plus one anchor.** Naming a container ("an inset panel") without deciding its plane and anchor produces the same-color box stack.
- **Reader-visible text never names a component.** `G1 切角容器`, `嵌套面板`, `洗色层` are internal vocabulary. `verify.py` flags a fixed set of these patterns; the rule itself is broader than the pattern list.

## 2. Plane and anchor assignment

This table is the component index: every component named in §3–§5 appears here with its layer, plane, and anchor. Plane choice, wash nesting, and the meaning of "adjacent" live in `visual-language.md` §2.1 and §3.8; `verify.py` warns when two stacked blocks share a plane.

| Component | Layer | Plane | Anchor (supporting marks) |
|---|---|---|---|
| Section lead / 导读 | carrier | `steel-wash` | solid seal column (3px top rule) |
| Marginalia card / 批注卡 | carrier | `steel-wash`, or `ochre-wash` for record notes | reversed band label (2px bottom rule) |
| Assertion matrix / 论断矩阵 | carrier | `paper` + `steel-wash` + `ink`, one per cell | reversed numeral strip per cell (2px frame; red top rule on the turning cell) |
| Essence field / 本质模型场 | carrier | `white` hook, optionally on an `olive-wash` model plane | 6px `deep-red` left bar (2px frame, hard offset shadow) |
| Boundary note strip | carrier | `paper` | 2px top rule (mono tag) |
| Inset panel / 嵌入面板 | container | `paper-deep` | reversed label (2px top rule) |
| Archival panel / 档案板 | container | `ochre`, or `ochre-wash` when the block must sit quietly | reversed tag (2px ink frame) |
| Archive card / 引文卡 | container | `paper-deep`; `white` when it floats over a field | 6–8px `ochre` left bar (hairline or 2px frame; hard offset shadow on the floating variant) |
| Code block | container | `ink` | the mass itself |
| Table shell | container | the surface it sits on | 2px ink header rule (1px row rules; inverted on a blueprint plate) |
| Review index | container | `paper` | 2px top rule (2px bottom rule, hairline row separators) |
| `plate.full` | container | `paper` | 2px ink frame (registration marks) |
| `plate.light` | container | the surface it sits on | none |
| Timetable / 年表 | encoding | `ochre-wash`, on the block or on a field wrapper | 2px left rule (row ticks) |
| Insight panel / 洞见面板 | overlay | `white` | reversed `ink` header band (2px `ink` frame, hard offset shadow) |
| Warning box / 易错框 | overlay | `white` | `deep-red` reversed band (2px `ink` frame, hard offset shadow) |
| Concluding verdict — wedge / 结论块 | overlay | `ink` | the mass itself |
| Concluding verdict — sentence / 结论句 | overlay | `paper` | red-underlined turn phrase (display scale) |
| Evidence collage / 证据拼贴 | layout | `olive` base + `white` float | hard offset shadow on the float (2px frames) |

Rows marked `encoding` or `layout` are selected by `visual-language.md` §3.3; this table only fixes how they are mounted.

**Anchor discipline.** An anchor is the one mass-bearing mark that identifies a component: a seal column, a reversed band or tag, a numeral strip, a rule of 2px or more, a hard offset shadow, or the mass of the block itself. One per component. Frames, hairlines, ticks, row separators, and the shadow a floating variant carries are supporting marks — a component may carry several, and they do not count as anchors. A hairline is not an anchor. `visual-language.md` §2.4 governs `clip-path`, and §3.8 governs adjacent dark blocks.

## 3. Exposition carriers

Text that used to sit on bare paper needs a plane and an anchor, not a box.

- **Section lead.** Use when the section opens with a framing claim, question, or constraint that the rest of the section tests. Do not use when the section opens directly with the mechanism, or when the lead would only restate the heading.
- **Annotated prose + marginalia card.** Use when the side note performs different reading work (history, notation, scope) that would interrupt the main line if inlined. Do not use when the note is necessary to follow the argument — that belongs in the main line — or when it is decorative.
- **Assertion matrix.** Use for two to four parallel assertions that must be compared at once, with one cell carrying the turn. Do not use for a dependency sequence (use a causal chain) or for more than four items (use a review index or a table).
- **Essence field.** One per page: the working model in one or two low-jargon sentences plus its breaking point. A second "essence" is a second model, not a second component.
- **Boundary note strip.** A short scope declaration placed beside the model it limits. Do not use it as a general disclaimer.

## 4. Containers

- **`plate.full`** frames a figure that needs registration or separation from the prose; **`plate.light`** lets a figure read as part of the prose flow. Never use a framed plate to give an unframed weak figure more presence.
- **Inset panel** holds a worked example, a secondary derivation, or a comparison that must stay near the prose. It is not the page's main mechanism; if the reader must trace it to follow the page, promote the encoding to a plate.
- **Archival panel** carries definitions, conventions, and dated evidence. Its record material (`ochre-wash`, or solid `ochre` when the block must dominate) is the point: do not use it for a mechanism. The **archive card** is its quotation-shaped sibling — `paper-deep`, or `white` when it floats over a field, marked by an `ochre` bar.
- **Code block** carries runnable evidence with its real output. Keep the command, input, and expected output together.
- **Table shell** carries a genuine two-axis lookup. If the reader only needs one dimension, use a readout or a list.
- **Review index** closes the page with anchors back into the sections. It is an index, not a second lesson.

## 5. Rhetorical overlays

Use only after the encoding is valid.

- **Insight panel** states an earned synthesis. If it could be written before the derivation, it is a heading, not an insight.
- **Warning box** names one specific failure, why it is attractive, and how to detect it. General advice belongs in prose.
- **Concluding verdict** closes a completed argument, and it belongs in the section whose argument it states — not automatically at the end of the page. Its two realizations are the rows in §2: the `ink` wedge, or a display-scale sentence on paper with the turn phrase underlined in red. Reserve `ink` for the wedge, and never let a verdict stand in for the trace, comparison, or derivation that proves it.

## 6. Anti-patterns

Names for the failures worth recognizing. Each rule lives in one place, so this list points at it instead of restating it.

| Anti-pattern | Recognizable by | Rule |
|---|---|---|
| Same-color box stack | semantically different components sharing one fill and frame | §2 above; `visual-language.md` §3.8 |
| De-planing | every surface back to bare paper plus hairlines, dead right margin | `visual-language.md` §3.8 |
| Wash nesting or adjacency | a wash inside a wash, or two stacked blocks on one plane | `visual-language.md` §2.1, §3.8; `verify.py` warns |
| Anchor inflation | two or more identity anchors competing for the same job, or an anchor that is only a hairline | §2 above |
| Container as encoding | a framed panel, colored grid, or layout standing in for the relation | `visual-language.md` §3.3, §5 |
| Utility sprawl | a page-specific class for every instance | §7 below |
| Leaked vocabulary | component, gate, or plan names visible to the reader | §1 above; `verify.py` flags a fixed set |

## 7. Adding a component

Add one only when no existing component can perform the operation on a defensible plane with a single anchor. Record in the planning file: reader question, operation, relation and evidence, plane, anchor, narrow/no-JS variant, and why the existing components fail, then add its row to the §2 index. Keep it in the page. Promote a component into `base-skeleton.css` only when it is a shared shell (mounting, table, code, review index), never because one page used it twice.
