# Response to reviewers

We thank the reviewers for their comments. Each comment is quoted below, followed by our response. Line numbers refer to the revised manuscript.

## Reviewer 1

### R1.0

> The manuscript proposes a two-state reduction of the SIR model for weekly influenza forecasting and tests it on one synthetic season.

**Response.**

This summary is accurate; no change was needed.

### R1.1

> The Assumptions paragraph states a closed population with no births or deaths, but the model equations contain birth and death terms. Please make these consistent.

**Response.**

We replaced the closed-population assumption: births and deaths now occur at the same per-capita rate mu, which keeps N constant as in the equations, and we note that mu is too small to matter within one season.

*Location:* revised.tex, lines 30-33.

### R1.2

> The recovery rate gamma is used in the model, but no value is given. Please report it.

**Response.**

We added the recovery rate, gamma = 0.25 per day, to the parameter table.

*Location:* revised.tex, line 52.

### R1.3

> The introduction names the moment-closure method as the closest approach, yet the results compare only with the full model. Please add a comparison with that method on the same season.

**Response.**

[AUTHOR INPUT NEEDED: the change log lists this change as planned, not made: "Compare the reduced model with the moment-closure method on the same synthetic season". Make the change and mark it done and confirmed, or decline it with a reason.]

### R1.4

> The abstract reports a 42% error reduction, while the Results section reports 31%. Please correct the abstract or explain the difference.

**Response.**

[AUTHOR INPUT NEEDED: the change log lists this change as done but not confirmed. Confirm that it was made: "We corrected the abstract to 31%, the value reported in the Results section."]

## Reviewer 2

### R2.0

> The reduced model is interesting and the paper is easy to follow.

**Response.**

No change was needed.

### R2.1

> The related-work discussion is thin. The authors should cite more recent literature on reduced-order epidemic models.

**Response.**

[AUTHOR INPUT NEEDED: no decision is recorded for R2.1. Give a decision and the response. The reviewer asks for references; this Skill suggests none. List the works you choose to cite, if any.]

### R2.2

> The Monte Carlo ensemble uses random initial infections, but the random seeds are not reported. Please state them so that the results can be reproduced.

**Response.**

[AUTHOR INPUT NEEDED: the change log says this was done at revised.tex, lines 64-65, but the diff changes none of those lines. Check the change and its location: "We now state the random seeds (1 to 200, one per run) in the Simulation study section."]

### R2.3

> The conclusions claim that the reduced model is optimal for all seasonal epidemics. One synthetic season cannot support this.

**Response.**

We removed the claims of proof and optimality, and the conclusions now say that the results come from one synthetic season.

*Location:* revised.tex, lines 95-97.

*Not changed:* We kept a recommendation about operational forecasting, now worded as testing the model alongside the full model rather than replacing it.

### R2.4

> An ensemble of 200 runs seems small. Please repeat the study with 10,000 runs.

**Response.**

We did not repeat the study with 10,000 runs. With 400 runs instead of 200, the mean absolute error changed by less than 0.5%, so 200 runs are enough for the comparison reported.

### R2.5

> The sensitivity figure is never referenced or discussed.

**Response.**

We now refer to the sensitivity figure in the Results section and state what it shows.

*Location:* revised.tex, lines 86-88.
