"""5. 訓練 TwoLayerNet 辨識手寫數字，比較 SGD / Momentum / Adam
   python scripts/05_train_digits.py           8×8 digits（內建，不需下載）
   python scripts/05_train_digits.py --mnist   28×28 MNIST（需下載一次，約 15 MB）"""
from _common import plt, save, ROOT
import json, os, sys, time
import numpy as np
from nn.data import load_digits_data, load_mnist_data
from nn.trainer import train

mnist = '--mnist' in sys.argv
xtr, ttr, xte, tte, shape = load_mnist_data() if mnist else load_digits_data()
print(f'訓練 {len(xtr)} 筆、測試 {len(xte)} 筆，輸入 {xtr.shape[1]} 維')
res, nets = {}, {}
for opt in ['SGD', 'Momentum', 'Adam']:
    t0 = time.perf_counter()
    net, h = train(xtr, ttr, xte, tte, hidden=100 if mnist else 64, optimizer=opt, epochs=10 if mnist else 40, seed=0)
    res[opt] = dict(h, seconds=time.perf_counter() - t0); nets[opt] = net
    print(f'{opt:<9} 測試正確率 {h["test_acc"][-1] * 100:.2f}%（{res[opt]["seconds"]:.1f} 秒）')
json.dump({k: {kk: vv for kk, vv in v.items()} for k, v in res.items()}, open(os.path.join(ROOT, 'figures', 'train_result.json'), 'w'), indent=1)

fig, axs = plt.subplots(1, 2, figsize=(12, 4))
for opt, c in zip(res, ['#9ca3af', '#2563eb', '#d97706']):
    axs[0].plot(res[opt]['loss'], color=c, label=opt)
    axs[1].plot(np.array(res[opt]['test_acc']) * 100, color=c, label=opt)
axs[0].set_title('訓練損失（交叉熵）'); axs[0].set_xlabel('epoch'); axs[0].legend()
axs[1].set_title('測試正確率 %'); axs[1].set_xlabel('epoch'); axs[1].legend(); axs[1].set_ylim(80, 100)
save(fig, '05_training_curves.png')

net = nets['Adam']; pred = net.predict(xte).argmax(1)
cm = np.zeros((10, 10), int)
for a, b in zip(tte, pred): cm[a, b] += 1
fig, axs = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={'width_ratios': [1, 1.15]})
axs[0].imshow(cm, cmap='Blues')
for i in range(10):
    for j in range(10):
        if cm[i, j]: axs[0].text(j, i, cm[i, j], ha='center', va='center', fontsize=8, color='white' if cm[i, j] > cm.max() / 2 else 'black')
axs[0].set_xticks(range(10)); axs[0].set_yticks(range(10)); axs[0].set_xlabel('預測'); axs[0].set_ylabel('實際'); axs[0].set_title('混淆矩陣（Adam）')
wrong = np.where(pred != tte)[0][:12]
axs[1].axis('off'); axs[1].set_title(f'分錯的樣本（共 {len(np.where(pred != tte)[0])} 筆，顯示前 {len(wrong)} 筆）')
for k, i in enumerate(wrong):
    a = fig.add_axes([0.53 + (k % 6) * 0.075, 0.5 - (k // 6) * 0.3, 0.065, 0.2])
    a.imshow(xte[i].reshape(shape), cmap='gray_r'); a.axis('off'); a.set_title(f'{tte[i]}→{pred[i]}', fontsize=9)
save(fig, '05_confusion_and_errors.png')
np.savez(os.path.join(ROOT, 'figures', 'model_adam.npz'), **net.params)
