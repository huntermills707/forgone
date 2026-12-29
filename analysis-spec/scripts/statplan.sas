/* SAS side of statplan. The rules live in tools/statplan.py, and this file only calls it, so every language behaves the same.
   NOT YET RUN IN SAS. Written from the documentation. Compare the first few entries in models.csv with what you logged.
   Needs SAS 9.4 with XCMD allowed (many servers turn it off), and python3 on the path, or %let SP_PYTHON=...;
   If XCMD is off, write the same name=value lines to a file and run this in a terminal:
     python3 tools/statplan.py call log_fit --args FILE
   Use from the project folder, or set SP_ROOT:  %include "tools/statplan.sas";
   Arguments travel in a file, one name=value per line. Text with commas needs %str(). Leave out what doesn't apply. */
options noxwait xsync;

%macro sp_setup;
  %global SP_ROOT SP_PYTHON SP_ANSWER;
  %if %length(&SP_ROOT) = 0 %then %let SP_ROOT = .;
  %if %length(&SP_PYTHON) = 0 %then %do;
    %if &SYSSCP = WIN %then %let SP_PYTHON = python;
    %else %let SP_PYTHON = python3;
  %end;
%mend sp_setup;
%sp_setup

/* Runs a function with the arguments in &argsfile. Stops on an error. The first line of the answer is in &SP_ANSWER */
%macro sp_send(fn, argsfile);
  %local result state;
  %let result = %sysfunc(pathname(work))/sp_result.txt;
  %let SP_ANSWER = ;
  %let state = none;
  %if %sysfunc(fileexist(&result)) %then %do;
    data _null_; length f $8; rc = filename(f, "&result"); rc = fdelete(f); rc = filename(f); run;
  %end;
  %if &SYSSCP = WIN %then %do;
    %sysexec cd /d "&SP_ROOT" && &SP_PYTHON tools/statplan.py call &fn --args "&argsfile" --result "&result";
  %end;
  %else %do;
    %sysexec cd "&SP_ROOT" && &SP_PYTHON tools/statplan.py call &fn --args "&argsfile" --result "&result";
  %end;
  %if %sysfunc(fileexist(&result)) %then %do;
    data _null_;
      infile "&result" truncover lrecl=32767 encoding="utf-8";
      length state $8; retain state;
      input line $char32767.;
      if _n_ = 1 then do; state = strip(line); call symputx("state", state, "L"); end;
      else do;
        if _n_ = 2 then call symputx("SP_ANSWER", line, "G");
        if state = "error" then putlog "ERROR: " line;
        else putlog line;
      end;
    run;
  %end;
  %if &state ne ok %then %do;
    %if &state = none %then %put ERROR: statplan did not answer. Check SP_ROOT, SP_PYTHON and that XCMD is allowed.;
    %abort cancel;
  %end;
%mend sp_send;

/* Writes the named macro variables to a file, one name=value per line, and sends them */
%macro sp_write_and_send(fn, names);
  %local args;
  %let args = %sysfunc(pathname(work))/sp_args.txt;
  data _null_;
    file "&args" lrecl=32767 encoding="utf-8";
    length name $32 value $32000 line $32100;
    do i = 1 to countw("&names", " ");
      name = scan("&names", i, " ");
      value = symget(strip(name));
      if not missing(value) then do; line = catx("=", name, value); put line; end;
    end;
  run;
  %sp_send(&fn, &args)
%mend sp_write_and_send;

/* %sp_load(D1, out=work.d1);   %sp_load(D1, out=work.d1, outcome=1, why=fit M1); */
%macro sp_load(item, out=, outcome=0, explore=0, why=);
  %local target blank_missing csv;
  %let target = &out;
  %let csv = %sysfunc(pathname(work))/sp_data.csv;
  %let out = &csv;
  %let blank_missing = 1;
  %sp_write_and_send(data, item outcome explore why out blank_missing)
  proc import datafile="&csv" out=&target dbms=csv replace; guessingrows=max; run;
  data _null_; length f $8; rc = filename(f, "&csv"); rc = fdelete(f); rc = filename(f); run;
%mend sp_load;

%macro sp_log_fit(item=, estimate=, se=, low=, high=, p=, n=, spec=, scale=, question=, note=, part=, error=);
  %sp_write_and_send(log_fit, item estimate se low high p n spec scale question note part error)
%mend sp_log_fit;
/* estimates=@work/sim.csv:b, ses=@work/sim.csv:se reads columns of a CSV file */
%macro sp_log_simulation(item=, truth=, estimates=, ses=, intervals=, failed=, note=);
  %sp_write_and_send(log_simulation, item truth estimates ses intervals failed note)
%mend sp_log_simulation;
%macro sp_log_swap_test(item=, truth=, estimate=, se=, note=);
  %sp_write_and_send(log_swap_test, item truth estimate se note)
%mend sp_log_swap_test;
%macro sp_log_check(item=, plot=, numbers=, saw=, measured=, figure=, lean=, verdict=, action=, on=);
  %sp_write_and_send(log_check, item plot numbers saw measured figure lean verdict action on)
%mend sp_log_check;
/* steps=@work/cohort.csv, with columns step and left. The first row is everyone */
%macro sp_log_cohort(steps=);
  %sp_write_and_send(log_cohort, steps)
%mend sp_log_cohort;
%macro sp_log_versions(also=);
  %local language versions;
  %let language = sas;
  %let versions = sas &SYSVER;
  %if %length(&also) %then %let versions = &versions, &also;
  %sp_write_and_send(log_versions, language versions)
%mend sp_log_versions;
