# The block length of the authors' R code for each series, with c = 2.
#
# Usage: Rscript pw_reference.R <ppw.R> <series.csv> <out.csv>
#
# <ppw.R> is the R translation of Andrew Patton's code by C. Parmeter and J. Racine
# ($Id: ppw.R,v 1.47 2008/12/12), which Patton, Politis and White (2009) name as the R version
# of their code: http://www.math.ucsd.edu/~politis/SOFT/ppwR.txt. It is not copied here.
# <series.csv> has the columns name and value, one row per observation, in order. The output
# has, for each series, BstarCB before rounding (round = FALSE caps it at Bmax), and with
# round = TRUE (rounded up).

args <- commandArgs(trailingOnly = TRUE)
source(args[1])
long <- read.csv(args[2], colClasses = c("character", "numeric"))
names_in_order <- unique(long$name)
rows <- lapply(names_in_order, function(name) {
  x <- long$value[long$name == name]
  data.frame(
    name = name,
    n = length(x),
    cb = sprintf("%.17g", b.star(x, c = 2)[1, "BstarCB"]),
    cb_rounded = sprintf("%.17g", b.star(x, c = 2, round = TRUE)[1, "BstarCB"])
  )
})
write.csv(do.call(rbind, rows), args[3], row.names = FALSE)
