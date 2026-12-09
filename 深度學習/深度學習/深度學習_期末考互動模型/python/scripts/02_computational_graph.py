"""2. 計算圖與誤差反向傳播：買 2 顆 100 元的蘋果，消費稅 1.1"""
from _common import ROOT
from nn.layers import MulLayer

apple, num, tax = 100, 2, 1.1
mul_apple, mul_tax = MulLayer(), MulLayer()
price = mul_tax.forward(mul_apple.forward(apple, num), tax)   # 正向傳播
d_apple_price, d_tax = mul_tax.backward(1)                    # 反向傳播（從 1 開始）
d_apple, d_num = mul_apple.backward(d_apple_price)
print(f'總金額 = {price:.0f}')
print(f'∂總金額/∂消費稅   = {d_tax:.1f}')
print(f'∂總金額/∂蘋果價格 = {d_apple:.1f}')
print(f'∂總金額/∂蘋果數量 = {d_num:.1f}')
