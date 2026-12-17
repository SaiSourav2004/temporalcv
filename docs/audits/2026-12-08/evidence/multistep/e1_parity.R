# E1 parity, R side. Reads data/manifest.csv and data/ds*.csv written by e1_parity.py and prints
# forecast::dm.test (varestimator "acf" and "bartlett") and sandwich::bwNeweyWest (prewhite = 0)
# for each dataset as CSV on stdout.
suppressPackageStartupMessages({
  library(forecast)
  library(sandwich)
})
args <- commandArgs(trailingOnly = TRUE)
dir <- args[1]
man <- read.csv(file.path(dir, "manifest.csv"), stringsAsFactors = FALSE)
cat("id,r_acf_stat,r_acf_p,r_bart_stat,r_bart_p,r_nw94_bw\n")
for (i in seq_len(nrow(man))) {
  row <- man[i, ]
  x <- read.csv(file.path(dir, paste0(row$id, ".csv")))
  alt <- switch(row$alternative, "two-sided" = "two.sided", row$alternative)
  pw <- if (row$loss == "absolute") 1 else 2
  a <- dm.test(x$e1, x$e2, alternative = alt, h = row$h, power = pw, varestimator = "acf")
  b <- dm.test(x$e1, x$e2, alternative = alt, h = row$h, power = pw, varestimator = "bartlett")
  d <- abs(x$e1)^pw - abs(x$e2)^pw
  bw <- bwNeweyWest(lm(d ~ 1), kernel = "Bartlett", prewhite = 0)
  cat(sprintf("%s,%.17g,%.17g,%.17g,%.17g,%.17g\n", row$id, a$statistic, a$p.value,
              b$statistic, b$p.value, bw))
}
cat(sprintf("# R %s, forecast %s, sandwich %s\n", getRversion(), packageVersion("forecast"),
            packageVersion("sandwich")))
