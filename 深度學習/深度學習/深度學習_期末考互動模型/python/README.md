# 深度學習：從感知機到誤差反向傳播（Python／NumPy 從零實作）

對應深度學習期末考的核心觀念（`../深度學習期末_核心報告.pdf`）。原本的互動網頁（`../深度學習期末_互動模型.html`）只能操作觀念示意；這裡用 **Python + NumPy 從零實作**整個神經網路，不使用 PyTorch、TensorFlow，所有前向與反向傳播都自己寫，並實際訓練手寫數字辨識。

## 成果

| 項目 | 結果 |
|---|---|
| 梯度確認：反向傳播 vs. 數值微分 | 平均絕對誤差約 1e-7；反向傳播比數值微分快數十到數百倍（視電腦而定） |
| TwoLayerNet（64–64–10）辨識 8×8 手寫數字 | 測試正確率：SGD 96.94%、Momentum 97.77%、Adam 97.77% |
| 單元測試 | 9/9 通過（每一層的反向傳播都與數值微分比對） |

![訓練曲線](figures/05_training_curves.png)
![混淆矩陣與分錯樣本](figures/05_confusion_and_errors.png)

## 程式架構

```
nn/                      自己實作的神經網路套件
├─ functions.py          step、sigmoid、ReLU、softmax（數值穩定版）、MSE、交叉熵
├─ gradient.py           中央差分數值微分、梯度下降
├─ layers.py             MulLayer、AddLayer、Relu、Sigmoid、Affine、SoftmaxWithLoss（各有 forward / backward）
├─ network.py            TwoLayerNet：Affine → ReLU → Affine → SoftmaxWithLoss，He 初始值
├─ optimizers.py         SGD、Momentum、Adam
├─ trainer.py            小批次訓練迴圈
└─ data.py               8×8 digits（內建，不需下載）／MNIST（--mnist，下載一次）
scripts/
├─ 01_perceptron_xor.py      AND / OR / NAND 與兩層感知機 XOR
├─ 02_computational_graph.py 蘋果計算圖：∂/∂稅 = 200、∂/∂價格 = 2.2、∂/∂數量 = 110
├─ 03_gradient_check.py      反向傳播 vs. 數值微分
├─ 04_gradient_descent.py    學習率太小／適中／震盪／發散；數值微分 h 的誤差
├─ 05_train_digits.py        訓練並比較三種最佳化方法
└─ 06_debug_twolayernet.py   期末考程式除錯題：重現兩個錯誤與修正
tests/test_nn.py         單元測試
app.py                   Streamlit 互動實驗室（感知機、梯度下降、即時訓練、數字辨識）
```

## 執行

```bash
pip install -r requirements.txt
python tests/test_nn.py
python scripts/05_train_digits.py          # 其他腳本同理，圖片輸出到 figures/
python scripts/05_train_digits.py --mnist  # 改用 MNIST（約 1 分鐘）
streamlit run app.py                       # 或雙擊 run_app.bat
```

scikit-learn 只用來讀取 digits／MNIST 資料集，模型本身沒有使用任何機器學習函式庫。

## 互動實驗室畫面

![感知機](figures/app_perceptron.png)
![訓練](figures/app_training.png)
![辨識](figures/app_predict.png)
