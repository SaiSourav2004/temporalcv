import random, math
random.seed(20261208)
R, n = 40000, 1000
vals = []
for _ in range(R):
    s = 0.0; path = []
    for i in range(n):
        s += random.gauss(0.0, 1.0); path.append(s)
    W1 = s
    acc = 0.0
    for i, w in enumerate(path, 1):
        b = w - (i / n) * W1
        acc += b * b
    # U1 = W(1)^2 / int (W(r)-rW(1))^2 dr with W(r)=S_[nr]/sqrt(n): ratio = n * W1^2 / sum(b^2) * ... scale
    vals.append((W1 * W1 / n) / (acc / (n * n)))
vals.sort()
for q in (0.90, 0.95, 0.975, 0.99):
    print(q, round(vals[int(q * R)], 2))
