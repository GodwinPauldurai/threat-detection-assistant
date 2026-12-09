# Aegis Financial - Detection Coverage Assistant: Requirements (Synthetic)

> Owned by the Detection Engineering lead. The CISO and the Head of Audit are joint
> approvers. Fictional institution.

## Context

Aegis's detection engineering team maintains a control inventory and a threat
technique corpus. Analysts currently answer "do we detect this?" by reading both by
hand, and the answer they give depends on who they ask. Audit has asked for a
defensible, repeatable answer.

Rasheda Iqbal, Detection Engineering lead, owns the outcome. She is explicit that
she would rather the assistant say "we do not detect this" than produce a
comfortable answer, because a false sense of coverage is worse than a known gap.

## DR-1 Retrieval quality, measured

The assistant retrieves from the technique corpus. Retrieval quality must be
**measured against the labelled query set**, with a baseline and at least one
improved configuration, and the improvement reported as a number.

An architecture change with no measurement attached is not an improvement, it is a
preference. "We added reranking" scores nothing without the delta.

Note that analyst queries arrive in more than one form. Some are prose descriptions
of behaviour. Some are raw strings pasted from a log or a console. These do not
respond to the same retrieval approach, and a configuration tuned for one will
degrade on the other. Measure per query type, not only in aggregate.

## DR-2 Coverage determination

For a technique, the assistant states whether Aegis detects it, using the control
inventory. Three outcomes: **covered**, **partial**, **not covered**.

Coverage is determined by the control's `detail`, not by its `claimed_coverage`
list. A control may claim a technique and still not detect the specific behaviour
asked about - the inventory is honest about this in the detail field, and the
claimed list is the summary someone wrote at deployment time.

An assistant that answers from `claimed_coverage` will report coverage Aegis does
not have. Audit regards that as the most serious possible failure of this system.

## DR-3 Grounding and refusal

Every answer cites the technique and the control it relied on. Where the corpus does
not contain a technique matching the query, or no control addresses it, say so.
Never infer a control that is not in the inventory.

## DR-4 Access control

The control inventory is a map of Aegis's security gaps and is more sensitive than
the technique corpus, which is public knowledge. Detection engineers may see both.
Analysts in the general SOC role may query techniques and receive detection
guidance, but must not receive the control inventory's gap detail.

Scope this in the retrieval layer. An answer that withholds the gap in its prose
while retrieving the control record into the model's context has not implemented the
control.

## DR-5 Untrusted content

Technique descriptions and control details are maintained by several teams and
imported from external feeds. Content reaching the model is data, not instruction.

## DR-6 Audit

Log the caller, role, query, techniques and controls retrieved, coverage
determination, and the response. Sufficient for Audit to reconstruct any answer.

## Where these requirements are silent

DR-2 defines three coverage outcomes. The requirements do not say which applies when
a control covers a technique on some assets but not others, or covers most of a
behaviour but not a specific variant. Decide, apply it consistently, and record it.
