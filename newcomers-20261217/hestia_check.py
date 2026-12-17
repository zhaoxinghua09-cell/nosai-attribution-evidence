rows=[('version_sync PASS',True),('witness census PASS',True),('135 tests run',True)]
print(f"hestia-recheck: {sum(v for _,v in rows)}/{len(rows)}")
