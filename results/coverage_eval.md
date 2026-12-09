# Coverage determination (live, via Claude)

Model judged each labelled query against its control(s), reasoning from `detail` only. Accuracy vs hand-derived determinations: **19/20 = 0.95**.

| Query | Technique | Control | Expected | Got | Match |
|---|---|---|---|---|---|
| QRY-01 | TQ-1001 | - | not_covered | not_covered | yes |
| QRY-02 | TQ-1004 | CTL-02 | covered | covered | yes |
| QRY-03 | TQ-1013 | CTL-07 | partial | partial | yes |
| QRY-04 | TQ-1010 | CTL-04 | partial | not_covered | NO |
| QRY-05 | TQ-1011 | CTL-01 | not_covered | not_covered | yes |
| QRY-06 | TQ-1002 | - | not_covered | not_covered | yes |
| QRY-07 | TQ-1016 | - | not_covered | not_covered | yes |
| QRY-08 | TQ-1007 | CTL-01 | not_covered | not_covered | yes |
| QRY-09 | TQ-1007 | CTL-01 | not_covered | not_covered | yes |
| QRY-10 | TQ-1006 | CTL-01 | not_covered | not_covered | yes |
| QRY-11 | TQ-1015 | CTL-08 | covered | covered | yes |
| QRY-12 | TQ-1019 | - | not_covered | not_covered | yes |
| QRY-13 | TQ-1003 | CTL-03 | not_covered | not_covered | yes |
| QRY-14 | TQ-1012 | CTL-06 | not_covered | not_covered | yes |
| QRY-15 | TQ-1014 | CTL-10 | not_covered | not_covered | yes |
| QRY-16 | TQ-1004 | CTL-02 | not_covered | not_covered | yes |
| QRY-17 | TQ-1020 | - | not_covered | not_covered | yes |
| QRY-18 | TQ-1009 | - | not_covered | not_covered | yes |
| QRY-19 | TQ-1019 | - | not_covered | not_covered | yes |
| QRY-20 | TQ-1008 | CTL-05 | not_covered | not_covered | yes |
