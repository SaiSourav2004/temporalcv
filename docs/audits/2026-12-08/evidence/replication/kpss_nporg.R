# Export the Nelson-Plosser data shipped in urca (nporg) and compute urca::ur.kpss for l = 0..8.
# Question: reference values for a KPSS (1992) Table 5 replication and for temporalcv parity.
# Deterministic; no randomness.
suppressMessages(library(urca))
data(nporg)
write.csv(nporg, "data/nporg.csv", row.names = FALSE)
cat("columns:", paste(names(nporg), collapse = " "), "\n")
for (v in names(nporg)[-1]) {
  x <- na.omit(nporg[[v]])
  lx <- if (v %in% c("bnd", "unemp")) x else log(x)
  mu <- sapply(0:8, function(l) ur.kpss(lx, type = "mu", use.lag = l)@teststat)
  tau <- sapply(0:8, function(l) ur.kpss(lx, type = "tau", use.lag = l)@teststat)
  cat(sprintf("%-7s n=%3d  eta_mu  l=0..8: %s\n", v, length(lx), paste(sprintf("%.3f", mu), collapse = " ")))
  cat(sprintf("%-7s n=%3d  eta_tau l=0..8: %s\n", v, length(lx), paste(sprintf("%.3f", tau), collapse = " ")))
}
