#!/usr/bin/env Rscript
# E13: run forecast::dm.test on error vectors written by Python (e13_dm_vs_r.py).
# Input: e13_data/manifest.csv (case, n) and e13_data/<case>.bin (2n little-endian float64:
# e1 then e2). Output: e13_data/r_dm.csv with statistic and p-value as C99 hex floats (%a),
# so no decimal round trip touches the numbers, and e13_data/r_echo.csv, the data as R read it.
suppressPackageStartupMessages(library(forecast))
args <- commandArgs(trailingOnly = TRUE)
dir <- if (length(args) > 0) args[1] else "e13_data"
man <- read.csv(file.path(dir, "manifest.csv"), stringsAsFactors = FALSE)

rows <- list()
echo <- list()
for (i in seq_len(nrow(man))) {
  case <- man$case[i]
  n <- man$n[i]
  con <- file(file.path(dir, paste0(case, ".bin")), "rb")
  x <- readBin(con, what = "double", n = 2 * n, size = 8, endian = "little")
  close(con)
  e1 <- x[1:n]
  e2 <- x[(n + 1):(2 * n)]
  echo[[case]] <- data.frame(case = case, i = seq_len(n),
                             e1 = sprintf("%a", e1), e2 = sprintf("%a", e2))
  for (h in c(1L, 2L, 4L)) for (power in c(1, 2)) for (alt in c("two.sided", "less", "greater"))
    for (ve in c("acf", "bartlett")) {
      fellback <- FALSE
      res <- withCallingHandlers(
        dm.test(e1, e2, alternative = alt, h = h, power = power, varestimator = ve),
        warning = function(w) {
          fellback <<- TRUE
          invokeRestart("muffleWarning")
        }
      )
      rows[[length(rows) + 1]] <- data.frame(
        case = case, n = n, h = h, power = power, alternative = alt, varestimator = ve,
        statistic = sprintf("%a", unname(res$statistic)),
        pvalue = sprintf("%a", res$p.value), fell_back_to_h1 = fellback
      )
    }
}
write.csv(do.call(rbind, rows), file.path(dir, "r_dm.csv"), row.names = FALSE)
write.csv(do.call(rbind, echo), file.path(dir, "r_echo.csv"), row.names = FALSE)
cat("R", R.version$major, ".", R.version$minor, " forecast ", as.character(packageVersion("forecast")),
    "; rows written: ", length(rows), "\n", sep = "")
