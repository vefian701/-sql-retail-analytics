import sqlite3

conn = sqlite3.connect("retail_analytics.db")
cur = conn.cursor()

with open("queries.sql") as f:
    sql = f.read()

# split on the comment-delimited blocks (each starts with /* --...)
blocks = sql.split("/* ---------------------------------------------------------------------")
blocks = [b for b in blocks if b.strip() and "SELECT" in b.upper()]

for b in blocks:
    # extract query title line (first non-empty line after the dashes, holds "N. TITLE")
    lines = b.strip().splitlines()
    title = lines[0].strip()
    query = b.split("--------------------------------------------------------------------- */")[-1].strip()
    print("=" * 90)
    print(title)
    print("=" * 90)
    try:
        cur.execute(query)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        print(" | ".join(cols))
        for r in rows[:15]:
            print(" | ".join(str(x) for x in r))
        if len(rows) > 15:
            print(f"... ({len(rows)} rows total)")
    except Exception as e:
        print("ERROR:", e)
    print()

conn.close()
