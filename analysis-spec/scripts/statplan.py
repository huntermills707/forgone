#!/usr/bin/env python3
"""Plan-driven statistical inference: one plan, one amendment log, one model log.

Command line (run anywhere inside the project):
  statplan.py init DIR [--language r] [--openspec]    create a project: python, r, julia, stata, sas or any other language
  statplan.py upgrade DIR              bring a project made with an earlier version up to date. Run from the skill's folder
  statplan.py qa FILE                  does the file look right? First rows, missing data, mixed values, duplicates. Run this first
  statplan.py causes                   read the arrows in the plan: what to adjust for, and what not to
  statplan.py add STEP                 add a notebook, only when the plan needs it:
                                       hypotheses, cohort, preprocessing, simulation, missing, models, checks
  statplan.py validate                 is the plan complete, and has each method been shown to work?
  statplan.py lock --approved-by NAME  freeze the plan (autonomous mode: --self-review "...")
  statplan.py data D1 [--outcome --why W | --explore]   write what may be seen of D1 to a CSV file (for any language)
  statplan.py call FUNCTION [name=value ...] [--args FILE] [--result FILE]
                                       run a logging or report function from any language. See references/languages.md
  statplan.py sections                 write the generated report sections to work/sections/, for reports without code
  statplan.py models [CLASS]           model classes, and the assumptions each must deal with
  statplan.py status                   plan version, what has been seen, tests run
  statplan.py check [--final]          find problems; --final also checks the report
  statplan.py amend --type data|assumption|results|error --title T --why W --impact I
                                       record edits made to plan.md since the last version
  statplan.py explain F3 "reason"      explain a repeated or unplanned fit

In notebooks:  import statplan as sp
  sp.load("D1")                             data with the outcome values hidden
  sp.load("D1", outcome=True, why="fit M1") the full data; needs a locked plan, and is logged
  sp.outcome_shape("D1")                    overall outcome distribution only, to help choose a model class
  sp.load("D1", part="explore")             the exploration part, outcome included, if the plan sets explore_share
  sp.log_fit("M1", estimate=, se=, p=, n=, spec=)      sp.log_simulation("M1", truth=, estimates=, ses=)
  sp.log_swap_test("M1", truth=, estimate=, se=)
  sp.log_check("C1", plot=, numbers=, saw=, measured=, figure=, lean=, action=)       sp.pool(estimates, ses)   Rubin's rules
  sp.results_table()  sp.checks_table()  sp.amendments_table()  sp.disclosures()    Markdown for the report

Private state is in .statplan/. This makes honest work easy to show. It can't stop someone reading the raw file elsewhere.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from statplan_lib.access import load, outcome_shape  # noqa: E402
from statplan_lib.bias import evalue, hidden_confounder, misrecorded_outcome  # noqa: E402
from statplan_lib.causes import causes_figure  # noqa: E402
from statplan_lib.cli import main  # noqa: E402
from statplan_lib.estimates import bootstrap, contrast, pool  # noqa: E402
from statplan_lib.log import (  # noqa: E402
    log_check,
    log_fit,
    log_simulation,
    log_swap_test,
    method_id,
    validation_status,
)
from statplan_lib.provenance import record_id  # noqa: E402
from statplan_lib.report import (  # noqa: E402
    amendments_table,
    checks_table,
    disclosures,
    quote,
    results_table,
)
from statplan_lib.store import PlanError  # noqa: E402
from statplan_lib.software import log_versions  # noqa: E402
from statplan_lib.study import baseline, cohort, cohort_figure, cohort_table, log_cohort  # noqa: E402

__all__ = [
    "PlanError", "amendments_table", "baseline", "bootstrap", "causes_figure", "checks_table", "cohort",
    "cohort_figure", "cohort_table", "contrast", "disclosures", "evalue", "hidden_confounder", "load",
    "log_check", "log_cohort", "log_versions", "log_fit", "log_simulation", "log_swap_test", "method_id", "misrecorded_outcome",
    "outcome_shape", "pool", "quote", "record_id", "results_table", "validation_status",
]  # fmt: skip

if __name__ == "__main__":
    main(__doc__)
