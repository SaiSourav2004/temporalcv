suppressMessages(library(forecast))
cases <- list(list(s=42,n=100,m1=0,s1=1,m2=0,s2=1,h=1,alt="two.sided",p=2),
              list(s=43,n=100,m1=0,s1=.5,m2=0,s2=1.5,h=1,alt="two.sided",p=2),
              list(s=44,n=100,m1=0,s1=1,m2=.3,s2=1,h=4,alt="two.sided",p=2),
              list(s=45,n=100,m1=0,s1=.8,m2=0,s2=1.2,h=1,alt="greater",p=2),
              list(s=46,n=30,m1=0,s1=1,m2=0,s2=1.5,h=1,alt="two.sided",p=2),
              list(s=47,n=100,m1=0,s1=1,m2=0,s2=1.3,h=1,alt="two.sided",p=1))
for (cs in cases) { set.seed(cs$s); e1<-rnorm(cs$n,cs$m1,cs$s1); e2<-rnorm(cs$n,cs$m2,cs$s2)
  a <- dm.test(e1,e2,alternative=cs$alt,h=cs$h,power=cs$p,varestimator="acf")
  b <- dm.test(e1,e2,alternative=cs$alt,h=cs$h,power=cs$p,varestimator="bartlett")
  cat(sprintf("seed=%d (each case freshly seeded): acf stat=%.3f p=%.4g | bartlett stat=%.3f p=%.4g\n", cs$s, a$statistic, a$p.value, b$statistic, b$p.value)) }
