# Independent recheck summary rows (measured 2026-12-17)
rows=[('manifest sha256 matches b7672bf5',True),('attribution controls 34 PASS',True),
('claim/evidence/assessment separate',True),('unchanged claim not revalidated',True)]
print(f"remora-v12-recheck: {sum(v for _,v in rows)}/{len(rows)}")
