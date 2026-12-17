# Final outputs (frozen run, 17 Dec 2026)

The output files of the hand-in (the written documents are in `docs/`), made by `python main.py rank` and checked with
`python main.py check` (PASS for all three datasets).

| File | Content |
|---|---|
| `ranking_CryoET_all.csv` | Vesicles: 376 candidates in 47 volumes. One column `file`, volumes in order, best candidate first within each volume |
| `ranking_WL_all.csv` | Placenta: 200 candidates in 20 volumes, same format |
| `ranking_lamellae_all.csv` | Lamellae: 676 labels of 169 images, best first within each image (paths as in `data.csv`) |
| `review_list_lamellae.csv` | Expert review list: the 55 lamella labels the quality alarm flags, worst estimated Dice first |
| `validation_report.txt` | All validation numbers of this run |
| `review_priority.csv` | Review strategy: what an expert should check, in order, over all three datasets (tier 1 nothing usable, tier 2 top pick doubtful, tier 3 where to look) |
| `maps_report.txt` | Test of the spatial error maps on the ground truth (maps: `python main.py maps` -> `results/maps/`) |

Rankings are only meaningful within one volume or image, never across them.
To remake: `python main.py rank`, then copy the files from `results/`.
