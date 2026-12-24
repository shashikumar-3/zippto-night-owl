# Phase 3–4 AI assistance and review

Appendix to the existing AI judgment record (24 December 2026).

- AI read the official source documents, refactored existing transformations into callable production functions, built the Decimal financial ledger, SQL answers, independent Python verification and documentation. No participant manual verification is claimed.
- Foundation correction: source manifest and downloader contained `zipto_night_owl` instead of the official `zippto_night_owl`. Corrected metadata only. Initial access-failure history is retained; the correct URL has not been freshly downloaded in this phase.
- Foundation test weakness: the old synthetic refund illustration supplied an explicit base ID for `A-R2`, although production only strips a terminal `-R`. Added production-function tests that reject unsupported `A-R2` as unresolved, preserve a refund sharing the original ID, aggregate multiple distinct partial refunds, and cover duplicates/test-refunds/boundaries. No new source convention was invented.
- Foundation guard: before refreshing the source manifest, compare current hashes with the prior manifest. The old post-run comparison alone would not detect a source change between runs.
- Actual implementation error: JSON auto-inference attempted to parse case-variant city keys as duplicate struct fields. Replaced broad inference with an explicit two-column schema for Q10/Q11. Did not use `ignore_errors`.
- Actual implementation error: the financial comparison helper treated Python bool as an integer and tried Decimal('True'). Excluded booleans from numeric comparison; boolean invariants now use exact equality.
- Actual drafting errors found in review: an early Q7 interpretation confused largest total loss (Gurugram) with worst loss per order (Hyderabad). An early Q5 sentence claimed worse night timeliness before reading the results. The measured night on-time rate is higher. Both narrative errors were corrected against executed SQL and independent Python results before publication. This illustrates why narrative claims also require checking.
- Financial judgment: literal source formula A is primary; alternative B reduces the 22% goods base by refunds. Both are published because refund accounting policy remains unspecified. Shared fixed-cost allocation is disclosed and is not represented as a causal experiment cost.
- Human authorization: user approved Phases 3–4 and explicitly asked to commit and push completed work automatically. Phase 5 remains unapproved.

- The existing validation gate now also runs production-backed synthetic fixtures; the old separate SQL imitation was removed. Final verification: 24 foundation checks, 148 independent financial checks, 15 pytest tests, and 21 byte-identical artifacts across reruns. Narrative review corrected the Q5/Q7 drafts before the final report.
