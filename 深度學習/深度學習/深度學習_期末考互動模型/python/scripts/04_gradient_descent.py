"""4. 梯度下降：f(x0, x1) = x0² + x1²，比較不同學習率"""
from _common import plt, save
import numpy as np
from nn.gradient import gradient_descent, numerical_diff

f = lambda x: x[0] ** 2 + x[1] ** 2
fig, axs = plt.subplots(1, 2, figsize=(12, 4.6))
g = np.linspace(-4, 4, 200); xx, yy = np.meshgrid(g, g)
axs[0].contour(xx, yy, xx ** 2 + yy ** 2, levels=12, colors='#d1d5db')
for lr, c in [(0.01, '#9ca3af'), (0.1, '#2563eb'), (0.95, '#d97706'), (1.02, '#dc2626')]:
    p = gradient_descent(f, [-3.0, 3.5], lr=lr, steps=20)
    p = p[np.all(np.abs(p) < 8, axis=1)]
    axs[0].plot(p[:, 0], p[:, 1], 'o-', ms=3, color=c, label=f'η = {lr}（終點距離 {np.hypot(*p[-1]):.2f}）')
    print(f'η={lr:<5} 20 步後 |x| = {np.hypot(*gradient_descent(f, [-3.0, 3.5], lr=lr, steps=20)[-1]):.4g}')
axs[0].set_xlim(-4, 4); axs[0].set_ylim(-4, 4); axs[0].set_aspect('equal'); axs[0].legend(fontsize=8, loc='lower right')
axs[0].set_title('學習率：太小（灰）、適中（藍）、震盪（橘）、發散（紅）')
hs = np.logspace(-12, 0, 60)
err = [abs(numerical_diff(np.sin, 1.0, h) - np.cos(1.0)) for h in hs]
axs[1].loglog(hs, np.maximum(err, 1e-17), 'o-', ms=3); axs[1].axvline(1e-4, color='#dc2626', ls='--', label='h = 1e-4')
axs[1].set_xlabel('h'); axs[1].set_ylabel('中央差分誤差'); axs[1].set_title('數值微分：h 太大有截斷誤差，太小有捨入誤差'); axs[1].legend()
save(fig, '04_gradient_descent.png')
