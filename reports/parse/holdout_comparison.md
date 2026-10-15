## Hold-out before/after (Phase 1 step 7)

Before: saved legacy parse outputs, not a rerun. After: each of the five hold-outs parsed exactly once with parser 2.0.0 after the tuning tests passed.

Frozen parser revision: `8c1fd031bea4f50f22884b5b651ccb3b7598d1bc`.

C007 and C015 exposed the roman-section and exhibit-heading failure classes, but were not used to develop the fixes. Roman development used the external CUAD F001 fixture; heading development used synthetic tests and C016's PDF. No parser changes were made after this hold-out run.

Each cell is **before → after**. These are structural diagnostics, not an accuracy score: more nodes or fewer warnings alone do not prove better parsing.

| Contract | Clauses | Numbered | Definitions | Tables | Warnings | Duplicate keys | Largest clause (chars) |
|-|-|-|-|-|-|-|-|
| C007 | 144 → 189 | 107 → 145 | 26 → 28 | 0 → 4 | 22 → 14 | 21 → 13 | 13018 → 6458 |
| C011 | 56 → 56 | 47 → 47 | 7 → 7 | 0 → 0 | 0 → 0 | 0 → 0 | 1867 → 1867 |
| C015 | 150 → 132 | 122 → 105 | 9 → 9 | 0 → 2 | 3 → 2 | 2 → 1 | 1891 → 1891 |
| C022 | 49 → 52 | 47 → 47 | 4 → 4 | 0 → 2 | 2 → 2 | 0 → 0 | 1020 → 862 |
| C024 | 63 → 66 | 61 → 61 | 13 → 13 | 0 → 2 | 0 → 0 | 0 → 0 | 2542 → 2542 |

### Largest citation units

| Contract | Before ID | After ID |
|-|-|-|
| C007 | C007:11(K)(3) | C007:Exhibit4/7 |
| C011 | C011:5.3(d)(i) | C011:5.3(d)(i) |
| C015 | C015:6~2(A) | C015:6~2(A) |
| C022 | C022:12.7 | C022:6.1(g) |
| C024 | C024:4.1 | C024:4.1 |

### Review observations

- C007: remaining Exhibit 4 duplication is unresolved (13 duplicate-key warnings),
  and its largest citation unit is still 6,458 characters. Do not treat the warning reduction
  as evidence that the entire hierarchy is correct. No follow-up tuning was performed.
- C015: titles now retain `SCHEDULE OF CHARGES AND FEES` and
  `SCHEDULE OF PROCESSING FEES`; neither is stored as `OF`. One duplicate base-clause
  key (`6`) and one numbering-gap warning remain.
- C011: structural counts and largest-clause length are unchanged.
- C022 and C024: table nodes were introduced. C022's two numbering-gap warnings remain;
  changed counts and the smaller C022 maximum do not by themselves prove better citations.
