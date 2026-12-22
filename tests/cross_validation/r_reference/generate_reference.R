#!/usr/bin/env Rscript
# Run forecast::dm.test on the error series in dm_data.csv and write what R returns.
#
# Usage: Rscript generate_reference.R <directory>     (make_reference.py calls it)
#
# Input, written by make_reference.py:
#   dm_data.csv       case, i, e1, e2. The errors are C99 hexadecimal floats, so that R
#                     reads the same bits that Python wrote; a decimal would be rounded
#                     by R's own parser.
# Output, committed as R wrote it:
#   dm_reference.csv  one row for each case, horizon, loss power and alternative, printed
#                     with 17 significant digits:
#                     - statistic, pvalue: dm.test(varestimator = "acf"), R's default;
#                     - fell_back_to_h1: whether that variance estimate was not positive,
#                       in which case R repeats the test at h = 1 and the two columns
#                       hold that result;
#                     - statistic_bartlett, pvalue_bartlett:
#                       dm.test(varestimator = "bartlett").
#   r_session.txt     the versions of R and of forecast that produced the file.
#   dm_echo.csv       the data as R read them, in hexadecimal. make_reference.py compares
#                     it with what it wrote; it is not committed.
#
# dm.test warns in one known case: its variance estimate is not positive and it repeats
# the test at h = 1. That warning sets fell_back_to_h1. Any other warning stops the script
# (options(warn = 2)), so that it cannot pass for the known one.
suppressPackageStartupMessages(library(forecast))
options(warn = 2)
FALLBACK <- "Variance is negative, proceeding with horizon"

args <- commandArgs(trailingOnly = TRUE)
dir <- if (length(args) > 0) args[1] else "."
data <- read.csv(file.path(dir, "dm_data.csv"), stringsAsFactors = FALSE,
                 colClasses = c("character", "integer", "character", "character"))
data$e1_value <- as.numeric(data$e1)
data$e2_value <- as.numeric(data$e2)

rows <- list()
for (case in unique(data$case)) {
  e1 <- data$e1_value[data$case == case]
  e2 <- data$e2_value[data$case == case]
  for (h in c(1L, 2L, 4L, 8L)) for (power in c(1, 2))
    for (alternative in c("two.sided", "less", "greater")) {
      fell_back <- FALSE
      result <- withCallingHandlers(
        dm.test(e1, e2, alternative = alternative, h = h, power = power,
                varestimator = "acf"),
        warning = function(w) {
          if (!grepl(FALLBACK, conditionMessage(w), fixed = TRUE))
            stop("dm.test warned of something else: ", conditionMessage(w))
          fell_back <<- TRUE
          invokeRestart("muffleWarning")
        }
      )
      bartlett <- dm.test(e1, e2, alternative = alternative, h = h, power = power,
                          varestimator = "bartlett")
      rows[[length(rows) + 1]] <- data.frame(
        case = case, n = length(e1), h = h, power = power, alternative = alternative,
        statistic = sprintf("%.17g", unname(result$statistic)),
        pvalue = sprintf("%.17g", result$p.value),
        fell_back_to_h1 = fell_back,
        statistic_bartlett = sprintf("%.17g", unname(bartlett$statistic)),
        pvalue_bartlett = sprintf("%.17g", bartlett$p.value)
      )
    }
}
write.csv(do.call(rbind, rows), file.path(dir, "dm_reference.csv"), row.names = FALSE,
          quote = FALSE)
write.csv(data.frame(case = data$case, i = data$i, e1 = sprintf("%a", data$e1_value),
                     e2 = sprintf("%a", data$e2_value)),
          file.path(dir, "dm_echo.csv"), row.names = FALSE, quote = FALSE)
writeLines(c(R.version.string,
             paste("forecast", as.character(packageVersion("forecast")))),
           file.path(dir, "r_session.txt"))
cat("rows written:", length(rows), "\n")
