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
        rows.extend(((f"EDGE-F-{i:02}",trace,balance,"forward"),(f"EDGE-M-{i:02}",mirror,-balance,"mirrored")))
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO reading_exemplars VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",rows)
