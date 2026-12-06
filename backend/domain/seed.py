"""Seed two original frames and paired synthetic lattice traces."""
def seed(conn):
    conn.execute("INSERT INTO type_chests VALUES ('CHEST-YUE','越纸活字原件木匣','WAX-YUE-01') ON CONFLICT DO NOTHING")
    conn.execute("INSERT INTO wood_type_frames VALUES ('FRAME-YUE-A','CHEST-YUE','PLATE-YA','unset'),"
                 "('FRAME-YUE-B','CHEST-YUE','PLATE-YB','unset') ON CONFLICT DO NOTHING")
    rows=[]
    for i in range(18):
        trace=f'lnx>>k{i%7}r|sp+v{i%5}>>kl|sp'
        mirror=trace[::-1].translate(str.maketrans("><","<>"))
        balance=.37+(i%6)*.055
        plate=f"PLATE-Y{'AB'[i%2]}"
        rows.extend(((f"EDGE-F-{i:02}",trace,balance,"forward",plate),
                     (f"EDGE-M-{i:02}",mirror,-balance,"mirrored",plate)))
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO reading_exemplars(code,glyph_trace,ink_balance,orientation,plate_marker) "
            "VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",rows)
        cursor.execute(
            "UPDATE reading_exemplars SET plate_marker="
            "'PLATE-Y'||(CASE WHEN substring(code from 8 for 2)::int % 2=0 THEN 'A' ELSE 'B' END) "
            "WHERE plate_marker IS NULL AND code ~ '^EDGE-[FM]-[0-9]{2}$'")
