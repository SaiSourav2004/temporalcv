# Reference values from R for r_parity.py. Reads data/r_parity_in.csv; prints key=value lines.
suppressMessages({library(forecast); library(sandwich); library(urca)})
d <- read.csv("data/r_parity_in.csv")
for (h in c(1, 4)) for (v in c("acf", "bartlett")) {
  r <- dm.test(as.numeric(na.omit(d$e1)), as.numeric(na.omit(d$e2)), h = h, power = 2, varestimator = v)
  cat(sprintf("dm_h%d_%s=%.10f\n", h, v, r$statistic))
}
x <- d$x
for (k in c("Bartlett", "Parzen", "Quadratic Spectral")) {
  lr <- lrvar(x, type = "Andrews", kernel = k, bw = 5, prewhite = FALSE, adjust = FALSE)
  cat(sprintf("lrvar_%s_bw5=%.12f\n", gsub(" ", "", k), lr * length(x)))
}
cat(sprintf("bwAndrews_bartlett=%.6f\n", bwAndrews(lm(x ~ 1), kernel = "Bartlett", prewhite = FALSE)))
cat(sprintf("bwNeweyWest_bartlett=%.6f\n", bwNeweyWest(lm(x ~ 1), kernel = "Bartlett", prewhite = FALSE)))
np <- read.csv("data/nporg.csv")
g <- log(na.omit(np$gnp.r))
cat(sprintf("urdf_gnpr_trend_lag2=%.6f\n", ur.df(g, type = "trend", lags = 2)@teststat[1]))
cat(sprintf("urpp_gnpr_trend_Zt_short=%.6f\n", ur.pp(g, type = "Z-tau", model = "trend", lags = "short")@teststat[1]))
