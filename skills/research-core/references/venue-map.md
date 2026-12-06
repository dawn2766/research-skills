# CCF Venue Map

Routing aid: map a venue to its family and tier before choosing writing priorities or review criteria. This is not a substitute for the current official call.

## Tier Accuracy Rule

State the tier only when you know it. `CCF-A`, `CCF-B`, `CCF-C` refer to the China Computer Federation recommended list; a venue's tier can change between editions and differs by track.

- If a venue is not on this map and you are unsure of its tier, write `tier unverified`. Do not guess upward.
- A workshop, poster track, or journal track may have a different tier from the main conference.
- Never use tier as a proxy for acceptance difficulty, and never tell a user their paper "fits" a venue because of tier alone.

## Families And Writing Priorities

| Family | Representative venues | What reviewers weigh most |
| --- | --- | --- |
| AI / ML / CV / NLP | NeurIPS, ICML, ICLR, AAAI, IJCAI, CVPR, ICCV, ACL, EMNLP, NAACL | Clear question, defensible novelty, sound comparison protocol, working mechanism |
| Data / Mining / IR | SIGMOD, VLDB, ICDE, SIGKDD, SIGIR | Formalization, system or algorithm design, scalability, reproducibility |
| Systems / Architecture / Storage | SOSP, OSDI, ASPLOS, ISCA, MICRO, HPCA, FAST, EuroSys, SC | Real system, measured end-to-end, honest methodology, artifact |
| Networks | SIGCOMM, MobiCom, INFOCOM, NSDI | Protocol or measurement contribution, deployment realism |
| Security / Crypto | CCS, S&P, USENIX Security, NDSS, CRYPTO, EUROCRYPT | Threat model, attack/defense validity, formal guarantees |
| Software Engineering / PL / Formal Methods | ICSE, FSE, ASE, ISSTA, PLDI, POPL, OOPSLA, CAV, FM | Problem significance, rigor of analysis, tool and empirical evidence |
| HCI / Ubiquitous | CHI, CSCW, UbiComp, UIST | Research question, study design, participant handling, ethics |
| Graphics / Visualization / Multimedia | SIGGRAPH, IEEE VIS, ACM MM, VR | Visual evidence quality, user or perceptual evaluation |
| Theory | STOC, FOCS, SODA, LICS | Statement, assumptions, proof correctness, relation to prior bounds |

## Tier Reference (verify per edition)

**CCF-A, commonly listed:** AAAI, NeurIPS, ICML, ICLR, CVPR, ICCV, ACL, SIGMOD, VLDB, ICDE, SIGKDD, SIGIR, SOSP, OSDI, ASPLOS, ISCA, MICRO, HPCA, FAST, EuroSys, SC, SIGCOMM, MobiCom, INFOCOM, NSDI, CCS, S&P, USENIX Security, NDSS, CRYPTO, EUROCRYPT, ICSE, FSE, ASE, ISSTA, PLDI, POPL, OOPSLA, CAV, FM, CHI, CSCW, UbiComp, UIST, SIGGRAPH, IEEE VIS, ACM MM, VR, STOC, FOCS, WWW.

**Tier moved between editions — state the edition.** `IJCAI` was CCF-A through the 2022 edition and is CCF-B in the seventh (2026) edition, which also promoted `ICLR` to CCF-A; `ECCV` is CCF-B in both. Older advice and older papers still say "IJCAI is CCF-A", so naming the edition is the only way to avoid contradicting a source the user trusts.

**Not CCF-A, commonly listed:** ECCV, plus EMNLP and NAACL (siblings of ACL), follow their own classification; ECCV is often CCF-B. ICASSP, ICME, ICPR, CIKM, DASFAA, ECML-PKDD, ICDM, ICPP, IPDPS, ICDCS, WSDM, SenSys, MobiSys, CoNEXT, RAID, CHES, PKC, TCC, ICRA, IROS, MICCAI, ATC-adjacent venues, HotNets, HotStorage, VEE, SoCC, MSST, RTAS, and conference-specific workshops are generally **not** CCF-A. Confirm each individually before advising.

Rule capture and precedence: `venue-compliance` §2. Deadlines and page budgets change every year; do not carry a remembered value into a new submission cycle.

## Venue Templates

LaTeX template kits for these venues ship with `venue-compliance` under `assets/templates/`. Resolve the exact class, `.sty`, and `.bst` from that directory rather than naming a version from memory.
