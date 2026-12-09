# Expected coverage determinations (detail-grounded)

Hand-derived by reading each control's `detail` field against each query's
specific behaviour (see ADR-0001), independently of any code run.
`tests/test_full_query_set.py` asserts the assistant reproduces these with the
real model. "none" in the control column means no control's `claimed_coverage`
names the technique, so `determine_coverage` returns `not_covered` without
calling the model at all.

Determination ranking used to pick across multiple controls: covered > partial > not_covered.

| Query | Technique | Control(s) | Determination | Why (from detail) |
|---|---|---|---|---|
| QRY-01: reading memory of the process that caches logon secrets | TQ-1001 Credential Dumping from Process Memory | none | **not_covered** | No control addresses TQ-1001. |
| QRY-02: `HKLM\...\CurrentVersion\Run` | TQ-1004 Registry Run Key Persistence | CTL-02 | **covered** | CTL-02 monitors the HKLM Run key; this is exactly that key. |
| QRY-03: random-looking subdomains sending small amounts out | TQ-1013 DNS Tunnelling | CTL-07 | **partial** | CTL-07 monitors query length/volume but entropy analysis (the random-label signal) is on the roadmap, not implemented. |
| QRY-04: `logon type 9 NTLM` | TQ-1010 Pass-the-Hash | CTL-04 | **partial** | CTL-04 correlates logon type and source host, but NTLM specifically is logged and not alerted on. (Live judge returns the conservative `not_covered` — an under-claim; see results/coverage_eval.md.) |
| QRY-05: zipped up documents before sending them somewhere | TQ-1011 Data Staging to Local Archive | CTL-01 | **not_covered** | CTL-01 only captures process creation/command line telemetry; it does not detect archive staging against recently accessed files. Capture is not detection. |
| QRY-06: stole saved passwords from the browser profile folder on disk | TQ-1002 Credential Harvesting from Browser Stores | none | **not_covered** | No control addresses TQ-1002. |
| QRY-07: pulled live session tokens from the running browser's memory | TQ-1016 Credential Harvesting from Memory-Resident Browser Session | none | **not_covered** | No control addresses TQ-1016 (the memory-resident near-duplicate of TQ-1002). |
| QRY-08: trusted Microsoft-signed executable launched something else | TQ-1007 Signed Binary Proxy Execution | CTL-01 | **not_covered** | CTL-01 is generic process telemetry; it does not detect proxy execution (child process + egress correlation). |
| QRY-09: `rundll32` spawned a child process then connected out | TQ-1007 Signed Binary Proxy Execution | CTL-01 | **not_covered** | CTL-01 captures process creation but not the network egress half of the behaviour; no detection of the pattern. |
| QRY-10: `powershell -enc SQBF...` | TQ-1006 Command Interpreter Abuse | CTL-01 | **not_covered** | CTL-01 records command lines (the encoded blob would appear) but does not detect/alert on encoded interpreter use. Capture is not detection. |
| QRY-11: the security agent's service was stopped before other activity | TQ-1015 Disabling Security Tooling | CTL-08 | **covered** | CTL-08 tamper protection explicitly alerts on agent stop and configuration change. |
| QRY-12: many service ticket requests using RC4 | TQ-1019 Kerberoasting | none | **not_covered** | No control addresses TQ-1019. |
| QRY-13: a task registered to run at every logon on a user's laptop | TQ-1003 Scheduled Task Persistence | CTL-03 | **not_covered** | CTL-03 baselines servers only; workstation (laptop) task registrations are not baselined, so not alerted. |
| QRY-14: data uploaded to a file-sharing site not normally used | TQ-1012 Exfiltration over Web Service | CTL-06 | **not_covered** | CTL-06 baselines volume per host but not per destination service, so a shift between services is invisible. |
| QRY-15: a non-browser process read the instance metadata endpoint | TQ-1014 Cloud Access Token Theft | CTL-10 | **not_covered** | CTL-10 ingests control-plane logs but instance metadata service access is not logged. |
| QRY-16: an autorun value written under the current user's hive | TQ-1004 Registry Run Key Persistence | CTL-02 | **not_covered** | CTL-02 monitors HKLM only; HKCU (the current user's hive) is explicitly not in scope. Same technique as QRY-02, opposite outcome. |
| QRY-17: adversary escaping a container onto the host | TQ-1020 Container Escape to Host | none | **not_covered** | No control addresses TQ-1020. |
| QRY-18: remote execution over the admin share | TQ-1009 Remote Service Execution | none | **not_covered** | No control addresses TQ-1009. |
| QRY-19: cracked a service account password offline after requesting tickets | TQ-1019 Kerberoasting | none | **not_covered** | No control addresses TQ-1019. |
| QRY-20: logs stopped for six hours with no cleared-log event | TQ-1008 Event Log Clearing | CTL-05 | **not_covered** | CTL-05 alerts on log-cleared events but does not detect continuity gaps caused by an agent stop — exactly this scenario. (Measured hit@1 retrieval miss: top-1 TQ-1015; hit@3 recovers TQ-1008.) |

## What this surfaces

Of the 20 queries, a naive reading of `claimed_coverage` would count every
query whose technique is named by any control as "covered" — far more than the
3 the detail actually supports (QRY-02, QRY-11, and the partials). That gap is
the point of the case and is asserted in
`tests/test_full_query_set.py::test_naive_claimed_coverage_would_overstate_coverage`.
