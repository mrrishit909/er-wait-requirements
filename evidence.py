"""Step 2: what CMS's emergency department measures can and cannot support, measured.

    ./venv/bin/python evidence.py   -> results/coverage.csv, missing_reasons.csv, latency.csv, by_volume.csv,
                                       psych_gap.csv, states.csv, distribution.csv

Source: CMS Provider Data Catalog, Timely and Effective Care - Hospital (yv7e-xc69), July 2026 release, emergency
department measures, and the Footnote Crosswalk (y9us-9xdf) that explains why a value is missing.
  OP_18b  median minutes from arrival to departure, patients sent home      OP_18c  the same, psychiatric/mental health patients
  OP_22   share of patients who left before being seen                     EDV     emergency department volume category
"""
from datetime import date
from pathlib import Path

import duckdb

HERE = Path(__file__).parent
R = HERE / "results"
RELEASED = date(2026, 7, 22)                         # the dataset's "modified" date in the CMS catalog
TODAY = date(2026, 10, 1)


def main():
    R.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute(f"""CREATE TABLE t AS SELECT "Facility ID" AS id, State AS state, "Measure ID" AS measure, Score AS score,
                          TRY_CAST(Score AS DOUBLE) AS value, Footnote AS footnote,
                          strptime("Start Date", '%m/%d/%Y')::DATE AS period_start, strptime("End Date", '%m/%d/%Y')::DATE AS period_end
                     FROM read_csv('{HERE}/data/raw/Timely_and_Effective_Care-Hospital.csv', all_varchar = true)
                    WHERE Condition = 'Emergency Department'""")
    con.execute(f"CREATE TABLE fn AS SELECT * FROM read_csv('{HERE}/data/raw/Footnote_Crosswalk.csv', all_varchar = true)")
    out = lambda name, sql: con.execute(f"COPY ({sql}) TO '{R / (name + '.csv')}' (HEADER)")

    out("coverage", """SELECT measure, count(*) AS hospitals_listed, count(value) AS with_a_number,
                              count(*) FILTER (WHERE measure = 'EDV' AND score <> 'Not Available') AS with_a_category,
                              count(*) FILTER (WHERE score = 'Not Available') AS not_available,
                              round(100.0 * count(*) FILTER (WHERE score = 'Not Available') / count(*), 1) AS pct_not_available
                         FROM t GROUP BY 1 ORDER BY 1""")
    out("missing_reasons", """SELECT t.measure, coalesce(f."Footnote Text", 'no footnote given') AS reason, count(*) AS hospitals
                                FROM t LEFT JOIN fn f ON f.Footnote = split_part(t.footnote, ',', 1)
                               WHERE t.score = 'Not Available' AND t.measure IN ('OP_18b', 'OP_18c', 'OP_22')
                               GROUP BY ALL ORDER BY 1, 3 DESC""")
    out("latency", f"""SELECT measure, min(period_start) AS period_start, max(period_end) AS period_end,
                              DATE '{RELEASED}' AS released, date_diff('day', max(period_end), DATE '{RELEASED}') AS days_from_period_end_to_release,
                              round(date_diff('day', max(period_end), DATE '{TODAY}') / 30.44, 1) AS months_old_on_{TODAY:%Y_%m_%d}
                         FROM t WHERE measure IN ('OP_18b', 'OP_18c', 'OP_22', 'EDV') GROUP BY 1 ORDER BY 1""")
    out("distribution", """SELECT measure, count(value) AS hospitals, quantile_cont(value, 0.1) AS p10, quantile_cont(value, 0.25) AS p25,
                                  median(value) AS median, quantile_cont(value, 0.75) AS p75, quantile_cont(value, 0.9) AS p90
                             FROM t WHERE measure IN ('OP_18b', 'OP_18c', 'OP_22') GROUP BY 1 ORDER BY 1""")
    out("by_volume", """SELECT v.score AS volume, count(*) AS hospitals, median(w.value) AS median_minutes_op18b,
                               median(l.value) AS median_pct_left_unseen
                          FROM t v JOIN t w ON w.id = v.id AND w.measure = 'OP_18b' AND w.value IS NOT NULL
                          LEFT JOIN t l ON l.id = v.id AND l.measure = 'OP_22'
                         WHERE v.measure = 'EDV' AND v.score <> 'Not Available'
                         GROUP BY 1 ORDER BY median_minutes_op18b""")
    out("psych_gap", """SELECT count(*) AS hospitals_with_both, median(p.value - g.value) AS median_extra_minutes,
                               quantile_cont(p.value - g.value, 0.9) AS p90_extra_minutes,
                               round(100.0 * avg((p.value >= 2 * g.value)::int), 1) AS pct_at_least_double
                          FROM t g JOIN t p ON p.id = g.id AND p.measure = 'OP_18c'
                         WHERE g.measure = 'OP_18b' AND g.value IS NOT NULL AND p.value IS NOT NULL""")
    out("states", """SELECT state, count(value) AS hospitals, median(value) AS median_minutes_op18b
                       FROM t WHERE measure = 'OP_18b' GROUP BY 1 HAVING count(value) >= 10 ORDER BY 3""")
    for f in ["coverage", "missing_reasons", "latency", "distribution", "by_volume", "psych_gap"]:
        print(f"== {f}\n", con.execute(f"SELECT * FROM '{R / (f + '.csv')}'").df().to_string(index=False))
    s = con.execute(f"SELECT * FROM '{R / 'states.csv'}'").df()
    print(s.head(3).to_string(index=False), "\n", s.tail(3).to_string(index=False))


if __name__ == "__main__":
    main()
