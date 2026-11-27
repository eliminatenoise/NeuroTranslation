"""Covariance matrix adaptation evolution strategy, (mu/mu_w, lambda)-CMA-ES with rank-one and rank-mu updates and
cumulative step-size adaptation, after Hansen, "The CMA Evolution Strategy: A Tutorial" (arXiv:1604.00772), default
strategy parameters of that tutorial (table 1). Maximises. NumPy only; deterministic for a given seed."""
import numpy as np


class CMAES:
    def __init__(self, mean, sigma, scales=None, popsize=24, seed=0):
        self.n = n = len(mean)
        self.mean = np.asarray(mean, float).copy()
        self.sigma = float(sigma)
        self.lam = int(popsize)
        self.mu = self.lam // 2
        w = np.log((self.lam + 1) / 2) - np.log(np.arange(1, self.mu + 1))
        self.w = w / w.sum()
        self.mueff = 1.0 / np.sum(self.w ** 2)
        self.cc = (4 + self.mueff / n) / (n + 4 + 2 * self.mueff / n)
        self.cs = (self.mueff + 2) / (n + self.mueff + 5)
        self.c1 = 2 / ((n + 1.3) ** 2 + self.mueff)
        self.cmu = min(1 - self.c1, 2 * (self.mueff - 2 + 1 / self.mueff) / ((n + 2) ** 2 + self.mueff))
        self.damps = 1 + 2 * max(0.0, np.sqrt((self.mueff - 1) / (n + 1)) - 1) + self.cs
        self.chin = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n ** 2))
        s = np.ones(n) if scales is None else np.asarray(scales, float)
        self.C = np.diag(s ** 2)
        self.B = np.eye(n)
        self.D = s.copy()
        self.pc = np.zeros(n)
        self.ps = np.zeros(n)
        self.gen = 0
        self.rng = np.random.default_rng(seed)
        self.best_x, self.best_f = self.mean.copy(), -np.inf
        self._z = self._y = None

    def ask(self):
        self._z = self.rng.standard_normal((self.lam, self.n))
        self._y = (self._z * self.D) @ self.B.T
        return self.mean + self.sigma * self._y

    def tell(self, X, f):
        f = np.asarray(f, float)
        order = np.argsort(-f, kind='stable')
        if f[order[0]] > self.best_f:
            self.best_f, self.best_x = float(f[order[0]]), np.asarray(X[order[0]], float).copy()
        ysel = self._y[order[:self.mu]]
        zsel = self._z[order[:self.mu]]
        yw = self.w @ ysel
        self.mean = self.mean + self.sigma * yw
        zw = self.w @ zsel
        self.ps = (1 - self.cs) * self.ps + np.sqrt(self.cs * (2 - self.cs) * self.mueff) * (self.B @ zw)
        self.gen += 1
        hsig = np.linalg.norm(self.ps) / np.sqrt(1 - (1 - self.cs) ** (2 * self.gen)) / self.chin < 1.4 + 2 / (self.n + 1)
        self.pc = (1 - self.cc) * self.pc + hsig * np.sqrt(self.cc * (2 - self.cc) * self.mueff) * yw
        rank_mu = (ysel.T * self.w) @ ysel
        dh = (1 - hsig) * self.cc * (2 - self.cc)
        self.C = (1 - self.c1 - self.cmu + self.c1 * dh) * self.C + self.c1 * np.outer(self.pc, self.pc) + self.cmu * rank_mu
        self.sigma *= np.exp((self.cs / self.damps) * (np.linalg.norm(self.ps) / self.chin - 1))
        self.C = np.triu(self.C) + np.triu(self.C, 1).T
        ev, self.B = np.linalg.eigh(self.C)
        self.D = np.sqrt(np.maximum(ev, 1e-20))

    def state(self):
        return {'gen': self.gen, 'sigma': self.sigma, 'mean': self.mean.tolist(), 'best_f': self.best_f,
                'best_x': self.best_x.tolist(), 'axis_ratio': float(self.D.max() / self.D.min())}
