* Stata side of statplan. The rules live in tools/statplan.py, and this file only calls it, so every language behaves the same.
* NOT YET RUN IN STATA. Written from the documentation. Compare the first few entries in models.csv with what you logged.
* Needs Stata 14 or later, and python3 on the path (or the PYTHON environment variable). Run from the project folder:
*   do tools/statplan.do
* Arguments travel in a file, one name=value per line, so text needs no quoting. Leave an option out if it doesn't apply.

capture program drop sp_send
program define sp_send, rclass
    * sp_send FUNCTION ARGSFILE : runs it, stops on an error, and returns the answer's first line in r(answer)
    version 14
    args fn argsfile
    local py : environment PYTHON
    if `"`py'"' == "" local py = cond(c(os) == "Windows", "python", "python3")
    tempfile result
    capture erase `"`result'"'
    quietly shell `py' tools/statplan.py call `fn' --args "`argsfile'" --result "`result'"
    capture confirm file `"`result'"'
    if _rc {
        display as error "statplan didn't answer. Is this the project folder, and is Python on the path?"
        exit 601
    }
    tempname h
    file open `h' using `"`result'"', read text
    file read `h' state
    file read `h' line
    local first `"`macval(line)'"'
    while r(eof) == 0 {
        if "`state'" == "error" display as error `"`macval(line)'"'
        else display as text `"`macval(line)'"'
        file read `h' line
    }
    file close `h'
    if "`state'" != "ok" exit 9
    return local answer `"`macval(first)'"'
end

capture program drop sp_call
program define sp_call, rclass
    * sp_call FUNCTION | name=value | name=value ...    for anything without its own command below
    version 14
    gettoken fn rest : 0, parse("|")
    local fn = trim("`fn'")
    tempfile a
    tempname h
    file open `h' using `"`a'"', write text replace
    while `"`macval(rest)'"' != "" {
        gettoken one rest : rest, parse("|")
        if `"`macval(one)'"' != "|" file write `h' `"`macval(one)'"' _n
    }
    file close `h'
    sp_send `fn' `"`a'"'
    return local answer `"`r(answer)'"'
end

capture program drop sp_load
program define sp_load
    * sp_load D1, clear                              outcome hidden
    * sp_load D1, outcome why(fit M1) clear          needs a locked, validated plan
    version 14
    syntax name(name=item) [, OUTcome EXPLORE WHY(string) CLEAR]
    tempfile a csv
    tempname h
    file open `h' using `"`a'"', write text replace
    file write `h' "item=`item'" _n `"out=`csv'"' _n "blank_missing=true" _n
    if "`outcome'" != "" file write `h' "outcome=true" _n
    if "`explore'" != "" file write `h' "explore=true" _n
    if `"`why'"' != "" file write `h' `"why=`why'"' _n
    file close `h'
    quietly sp_send data `"`a'"'
    import delimited using `"`csv'"', `clear' varnames(1) case(preserve) encoding("utf-8")
end

* One command per logging function: sp_log_fit M1, estimate(-5.2) se(0.8) ...
capture program drop sp_log
program define sp_log
    version 14
    gettoken fn 0 : 0
    syntax [anything(name=item)] [, ESTIMATE(string) SE(string) LOW(string) HIGH(string) P(string) N(string)   ///
        SPEC(string) SCALE(string) QUESTION(string) NOTE(string) PART(string) ERROR(string)                    ///
        TRUTH(string) ESTIMATES(string) SES(string) INTERVALS(string) FAILED(string)                           ///
        PLOT(string) NUMBERS(string) SAW(string) MEASURED(string) FIGURE(string) LEAN(string) VERDICT(string)   ///
        ACTION(string) ON(string) STEPS(string) LANGUAGE(string) VERSIONS(string)]
    tempfile a
    tempname h
    file open `h' using `"`a'"', write text replace
    if `"`item'"' != "" file write `h' `"item=`item'"' _n
    foreach k in estimate se low high p n spec scale question note part error truth estimates ses intervals failed ///
        plot numbers saw measured figure lean verdict action on steps language versions {
        if `"`macval(`k')'"' != "" file write `h' `"`k'=`macval(`k')'"' _n
    }
    file close `h'
    sp_send `fn' `"`a'"'
end
foreach f in log_fit log_simulation log_swap_test log_check log_cohort {
    capture program drop sp_`f'
}
program define sp_log_fit
    sp_log log_fit `macval(0)'
end
program define sp_log_simulation
    * estimates(@work/sim.csv:b) ses(@work/sim.csv:se) reads columns of a CSV file
    sp_log log_simulation `macval(0)'
end
program define sp_log_swap_test
    sp_log log_swap_test `macval(0)'
end
program define sp_log_check
    sp_log log_check `macval(0)'
end
program define sp_log_cohort
    * steps(@work/cohort.csv), with columns step and left. The first row is everyone
    sp_log log_cohort `macval(0)'
end

capture program drop sp_log_versions
program define sp_log_versions
    * sp_log_versions, also(reghdfe 6.12.3, ftools 2.49.1)
    version 14
    syntax [, ALSO(string)]
    local v : display %4.1f c(stata_version)
    local v = trim("`v'")
    if `"`also'"' != "" local also `", `also'"'
    sp_log log_versions, language(stata) versions(stata `v'`also')
end
