"""From raw records to one row per person. Everything about a person comes from before their start date."""
import pandas as pd
D = lambda s: pd.to_datetime(s)
def people(patients, rx, dx):
    """New starters: the first prescription ever is the start. dx may leave out falls: nothing here needs them."""
    f = rx.drop_duplicates().sort_values(["person", "date"]); first = f.groupby("person").first().rename(columns=dict(date="start")); same = f[f.date == f.person.map(first.start)].groupby("person").drug.nunique()
    p = patients.merge(first, on="person", validate="one_to_one"); p["both_same_day"] = p.person.map(same) > 1; p["history_days"] = (D(p.start) - D(p.records_from)).dt.days
    p["age"] = D(p.start).dt.year - p.birth_year; p["drug_a"] = (p.drug == "A").astype(int); p["female"] = (p.sex == "F").astype(int)
    b = dx.merge(p[["person", "start"]], on="person"); b = b[b.date < b.start]
    for name, code in (("diabetes", "E11"), ("osteoporosis", "M81"), ("hypertension", "I10")): p[name] = p.person.isin(b[b.code == code].person).astype(int)
    return p
def follow(p, dx, codes, days=365):
    """Time to the first of these codes after the start, up to a year or the end of the records."""
    e = dx[dx.code.isin(codes)].merge(p[["person", "start"]], on="person"); e = e[e.date > e.start].groupby("person").date.min(); t = (D(p.person.map(e)) - D(p.start)).dt.days; c = (D(p.records_to) - D(p.start)).dt.days.clip(upper=days)
    return p.assign(event=((t <= c) & t.notna()).astype(int), days=t.where(t <= c, c).clip(lower=.5))
def fell_before(p, dx):
    e = dx[dx.code.isin(["W18", "W19"])].merge(p[["person", "start"]], on="person"); gap = (D(e.start) - D(e.date)).dt.days; return p.person.isin(e[(gap >= 0) & (gap <= 365)].person)
RULES = [("E1: aged 60 or older at the start", lambda d: d.age >= 60), ("E2: a year of records before the start", lambda d: d.history_days >= 365), ("E3: not both drugs on the first day", lambda d: ~d.both_same_day)]
