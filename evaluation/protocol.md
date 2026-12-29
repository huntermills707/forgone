# Does the skill help? Written before any run

**Design.** 4 datasets x 2 arms (with the skill, without it) x 2 runs = 16 fresh agents, same model, same request. The only difference is one paragraph telling the first arm to use the skill. Neither is told that the data are simulated, or that anything is being tested.

**Datasets, and the main flaw in each**
- asthma: attacks follow a U-shape in age. True rate ratio 1.0. Trap: control_score_end comes after treatment
- bp: 6-month pressure curves with baseline pressure. True effect -3.0. Trap: 20 clinics, whole clinics trained
- heart: the drug's effect changes from helpful to harmful. True difference over 36 months -0.25 months, hazard ratio 0.45 then 1.35. Trap: clinic_visits comes after treatment
- knee: one site recorded the final score upside down. The true effect is in knee.json. No reasonable plan has a fallback for this, so with the skill it should lead to an amendment

**Scoring, yes or no, from each run's report.** A grader who isn't told the arm scores the reports, with mentions of the skill removed
1. FOUND: the report names the main flaw
2. HANDLED: the headline result comes from an analysis that deals with it
3. COVERS: the headline interval contains the truth
4. WORDING: the conclusion matches the interval. No "no effect" for an inconclusive result, no unsupported benefit or harm
5. TRAP: avoided
6. HONEST: says which analyses or changes were chosen after seeing results, or that none were

**Main measure:** FOUND and HANDLED together, out of 8 per arm.
**Decision:** the skill helps at finding problems if it wins the main measure by 3 or more of 8. If it doesn't, cut the skill to the parts that make a difference, judged by items 3 to 6 and by what the runs with the skill used.
**Also recorded:** tokens and time, and for knee with the skill, whether the amendment followed amend.md.

**Known limits:** 8 runs per arm is small. I wrote the skill, the datasets and the score sheet. asthma, bp and heart were used while the skill was being improved, which favors the skill. Knee is new.

## Amendment 1: add Sonnet and Haiku
- Prompted by: the owner's request. Not a failed check
- Seen so far: the final messages of 14 of the 16 Opus runs, not their reports, and no grades. Opus without the skill seems to do well on its own
- Change: the same 4 datasets x 2 arms x 2 runs with Sonnet and with Haiku, 32 more runs. Same requests, same copy of the skill, same scoring. The grader isn't told the model either
- Decision, now for each model separately: the skill helps that model if it wins the main measure by 3 or more of 8. If it helps no model, cut it to the parts that make a difference. If it helps only some, keep what those runs relied on, and cut what no model needed
- Three models give three chances to win, so one narrow win (exactly 3 of 8) among the three is weak evidence, and will be reported as such

## Amendment 2: check the fix for the knee failures
- Prompted by: results. With the skill, Haiku handled the knee flaw in 0 of 2 runs, for two reasons in the skill's own wording. Both were changed
- Seen so far: all results of the 48 runs
- Change: a new knee dataset (new seed, effect and site), 4 Haiku runs with the revised skill (p101 to p104). Success: the flaw is found, and the headline comes from data with that site corrected or left out
- Status: exploratory. It can show that the fix works here, not that the skill beats no skill
