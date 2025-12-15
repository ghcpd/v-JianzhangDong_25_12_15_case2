from pathlib import Path

p = Path(r'd:\projects\v-JianzhangDong_25_12_15_case2\fast-oswe-1206\v-JianzhangDong_25_12_15_case2\input_backup.py')
for i,l in enumerate(p.read_text().splitlines(),1):
    print(f"{i:3}: {l}")
