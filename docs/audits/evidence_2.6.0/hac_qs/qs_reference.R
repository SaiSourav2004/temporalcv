# Reference values from R's sandwich for qs_reference.py, which writes the CSV files it reads.
# Usage: Rscript qs_reference.R <folder>. Prints key=value lines.
# Every call has prewhite = FALSE and adjust = FALSE. R's bw is temporalcv's bandwidth + 1:
# temporalcv weighs lag j with QS(j / (bandwidth + 1)).
suppressMessages(library(sandwich))
folder <- commandArgs(trailingOnly = TRUE)[1]
kernels <- c(quadratic_spectral = "Quadratic Spectral", bartlett = "Bartlett", parzen = "Parzen")

# An object whose estimating functions are given: kernHAC() weighs these scores as they are.
estfun.fixed_scores <- function(x, ...) x$scores
bread.fixed_scores <- function(x, ...) x$bread
fixed <- function(scores, bread) structure(list(scores = scores, bread = bread), class = "fixed_scores")
out <- function(key, value) cat(sprintf("%s=%.17g\n", key, value))

# Omega of one series: lrvar() is the variance of its mean, so lrvar() * n.
for (name in c("audit", "hand", "alternating12", "alternating40")) {
  x <- read.csv(file.path(folder, paste0(name, ".csv")))$x
  for (k in names(kernels)) for (b in c(1, 3, 4, 8)) {
    lr <- lrvar(x, type = "Andrews", kernel = kernels[[k]], bw = b + 1, prewhite = FALSE, adjust = FALSE)
    out(sprintf("omega_%s_%s_%d", name, k, b), lr * length(x))
  }
  w <- weightsAndrews(lm(x ~ 1), bw = 2, kernel = "Quadratic Spectral", prewhite = FALSE)
  out(sprintf("weights_kept_%s_bw1", name), length(w))
  out(sprintf("n_%s", name), length(x))
}

# The test file's reference inputs: residuals e and a design X of three columns.
d <- read.csv(file.path(folder, "reference.csv"))
e <- d$e
X <- as.matrix(d[, c("x1", "x2", "x3")])
n <- length(e)
for (b in c(3, 4, 8)) {
  se <- sqrt(lrvar(e, type = "Andrews", kernel = "Quadratic Spectral", bw = b + 1,
                   prewhite = FALSE, adjust = FALSE))
  out(sprintf("se_reference_%d", b), se)
  cov <- kernHAC(fixed(e * X, solve(crossprod(X) / n)), bw = b + 1, kernel = "Quadratic Spectral",
                 prewhite = FALSE, adjust = FALSE)
  for (i in 1:3) for (j in 1:3) out(sprintf("sandwich_reference_%d_%d%d", b, i - 1, j - 1), cov[i, j])
  scores <- scale(cbind(e, e * X[, 2]), scale = FALSE)
  omega <- kernHAC(fixed(scores, diag(2)), bw = b + 1, kernel = "Quadratic Spectral",
                   prewhite = FALSE, adjust = FALSE, sandwich = FALSE)
  for (i in 1:2) for (j in 1:2) out(sprintf("omega2_reference_%d_%d%d", b, i - 1, j - 1), omega[i, j])
  w <- weightsAndrews(fixed(e * X, diag(3)), bw = b + 1, kernel = "Quadratic Spectral", prewhite = FALSE)
  out(sprintf("weights_kept_reference_%d", b), length(w))
}
out("n_reference", n)
cat(sprintf("sandwich_version=%s\n", as.character(packageVersion("sandwich"))))
