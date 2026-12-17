RESULTS
=======
Each dataset has its own folder. Every folder has a README.txt that says what
its files mean and what happened in the run that made them.

  vesicles/     cryo-ET tomograms with synaptic vesicles (CryoET001 ...)
  placenta/     synchrotron CT volumes of placenta (WL001 ...)
  lamellae/     2D cryo-FIB SEM images of lamellae
  evaluation/   how well the ranking works on the volumes with ground truth
                (only after "python main.py evaluate")

A folder is only rewritten when its dataset is run again, so its README shows
the date of its own run.
