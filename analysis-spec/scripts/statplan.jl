# Julia side of statplan. The rules live in tools/statplan.py, and this file only calls it, so every language behaves the same.
# Needs python3 on the path (or the PYTHON environment variable), and no Julia packages.
#   include("tools/statplan.jl"); using .Statplan
module Statplan

export sp_root, sp_call, sp_load, sp_outcome_shape, sp_log_fit, sp_log_simulation, sp_log_swap_test, sp_log_check,
    sp_log_cohort, sp_log_versions, sp_quote, sp_method_id, sp_validation_status, sp_diagnose

"The project folder: the one that holds plan.md and .statplan."
function sp_root()
    d = abspath(pwd())
    while true
        isfile(joinpath(d, "plan.md")) && isdir(joinpath(d, ".statplan")) && return d
        dirname(d) == d && error("No project found here. Change into the project folder.")
        d = dirname(d)
    end
end

# ---- a small JSON writer, so that no package is needed ----
function json(x::AbstractString)
    io = IOBuffer(); print(io, '"')
    for c in x
        c == '"' ? print(io, "\\\"") : c == '\\' ? print(io, "\\\\") : c == '\n' ? print(io, "\\n") :
        c < ' ' ? print(io, "\\u", string(UInt32(c), base = 16, pad = 4)) : print(io, c)
    end
    print(io, '"'); String(take!(io))
end
json(::Union{Nothing,Missing}) = "null"
json(x::Bool) = x ? "true" : "false"
json(x::Integer) = string(x)
json(x::Real) = isnan(x) ? "NaN" : isinf(x) ? (x > 0 ? "Infinity" : "-Infinity") : string(Float64(x))
json(x::Symbol) = json(String(x))
json(x::Union{AbstractVector,Tuple}) = "[" * join(map(json, collect(x)), ",") * "]"
json(x::Union{AbstractDict,NamedTuple}) = "{" * join((json(string(k)) * ":" * json(v) for (k, v) in pairs(x)), ",") * "}"

function run_tool(script, args; input = "")
    out, err = IOBuffer(), IOBuffer()
    cmd = Cmd(`$(get(ENV, "PYTHON", "python3")) $(joinpath("tools", script)) $args`; dir = sp_root(), ignorestatus = true)
    p = run(pipeline(cmd; stdin = IOBuffer(input), stdout = out, stderr = err))
    text = String(take!(out)); success(p) || error(strip(String(take!(err)) * text))
    String(rstrip(text))
end

"Any function in the table of references/languages.md. Arguments that are `nothing` are left out."
sp_call(fn; args...) = run_tool("statplan.py", ["call", String(fn)]; input = json(Dict(k => v for (k, v) in args if v !== nothing)))

"""
    sp_load(read, "D1"; outcome = false, why = "", explore = false)

Read a planned data source under the plan's rules. `read` is your own reader: `path -> CSV.read(path, DataFrame)`.
Outcomes stay hidden unless `outcome = true`, which needs a locked, validated plan and a reason.
"""
function sp_load(read, item; outcome = false, why = "", explore = false)
    f = tempname() * ".csv"
    try
        sp_call("data"; item, outcome, why, explore, out = f, blank_missing = true); return read(f)
    finally
        rm(f; force = true)
    end
end
sp_outcome_shape(item) = sp_call("outcome_shape"; item)

# ---- log. Arguments as in Python ----
# item, estimate are sent even when they are nothing: leaving them out must be a decision
function sp_log_fit(item; estimate = nothing, args...)
    a = Dict{Symbol,Any}(k => v for (k, v) in args if v !== nothing); a[:item] = item; a[:estimate] = estimate
    run_tool("statplan.py", ["call", "log_fit"]; input = json(a))
end
sp_log_simulation(item; truth, estimates, args...) = sp_call("log_simulation"; item, truth, estimates, args...)
sp_log_swap_test(item; truth, estimate, se, args...) = sp_call("log_swap_test"; item, truth, estimate, se, args...)
sp_log_check(item; plot, numbers, measured = "", args...) = sp_call("log_check"; item, plot, numbers, measured = string(measured), args...)
"steps: a vector of (step = \"E1: adults\", left = 812), the first being everyone."
sp_log_cohort(steps) = sp_call("log_cohort"; steps)
"Record versions. Packages in the project's own environment are found without this. Add others as `name = \"1.2.3\"`."
sp_log_versions(; versions...) = sp_call("log_versions"; language = "julia", versions = merge(Dict("julia" => string(VERSION)), Dict(string(k) => string(v) for (k, v) in versions)))
sp_quote(item) = sp_call("quote"; item)
sp_method_id(item) = sp_call("method_id"; item)
sp_validation_status(item) = println(sp_call("validation_status"; item))

"Draw a model check and measure it: `sp_diagnose(\"ols\", \"work/m1.csv\"; y = \"y\", x = [\"x\", \"age\"], out = \"work/c1\")`."
function sp_diagnose(command, file; out, args...)
    a = String[command, file]
    for (k, v) in args; push!(a, "--" * replace(string(k), "_" => "-")); append!(a, string.(v isa AbstractVector ? v : [v])); end
    run_tool("diagnose.py", [a; "--out"; out])
    (figure = joinpath(sp_root(), out * ".png"), results = joinpath(sp_root(), out * ".txt"))
end

end
