"""1. 感知機：AND / OR / NAND 一條直線即可，XOR 需要兩層"""
from _common import plt, save
import numpy as np
from nn.functions import step

GATES = {'AND': (0.5, 0.5, -0.7), 'OR': (0.5, 0.5, -0.2), 'NAND': (-0.5, -0.5, 0.7)}
gate = lambda name, x1, x2: step(GATES[name][0] * x1 + GATES[name][1] * x2 + GATES[name][2])
xor = lambda x1, x2: gate('AND', gate('NAND', x1, x2), gate('OR', x1, x2))   # 兩層感知機

X = np.array([[0, 0], [1, 0], [0, 1], [1, 1]])
print('x1 x2 | AND OR NAND | s1=NAND s2=OR | XOR')
for x1, x2 in X:
    s1, s2 = gate('NAND', x1, x2), gate('OR', x1, x2)
    print(f' {x1}  {x2} |  {gate("AND", x1, x2)}   {gate("OR", x1, x2)}   {gate("NAND", x1, x2)}  |    {s1}      {s2}   |  {xor(x1, x2)}')

g = np.linspace(-0.5, 1.5, 300); xx, yy = np.meshgrid(g, g)
fig, axs = plt.subplots(1, 4, figsize=(14, 3.6))
for ax, name in zip(axs, ['AND', 'OR', 'NAND', 'XOR']):
    z = xor(xx, yy) if name == 'XOR' else gate(name, xx, yy)
    ax.contourf(xx, yy, z, levels=[-0.5, 0.5, 1.5], colors=['#f3f4f6', '#c4b5fd'])
    out = [xor(a, b) if name == 'XOR' else gate(name, a, b) for a, b in X]
    ax.scatter(X[:, 0], X[:, 1], c=['#7c3aed' if o else 'white' for o in out], edgecolors='k', s=120, zorder=3)
    ax.set_title(name + ('（兩層：AND(NAND, OR)）' if name == 'XOR' else '（一條直線）')); ax.set_xlim(-.5, 1.5); ax.set_ylim(-.5, 1.5)
    ax.set_xlabel('x₁'); ax.set_ylabel('x₂'); ax.set_aspect('equal')
save(fig, '01_perceptron_xor.png')
