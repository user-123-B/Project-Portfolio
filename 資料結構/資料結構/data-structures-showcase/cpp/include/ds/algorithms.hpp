// algorithms.hpp — 找零（貪婪 vs 動態規劃）、運算式轉換（調度場演算法）、停車費
#pragma once
#include <map>
#include <optional>
#include <string>
#include <vector>

namespace ds {

using Coins = std::map<int, int>;                 // 面額 → 枚數

// 貪婪法：由大面額開始拿；有限硬幣時可能找不開（即使有解）
std::optional<Coins> changeGreedy(int amount, const Coins& inventory);

// 有限硬幣動態規劃（bounded coin change）：dp[v] = 湊出 v 的最少枚數
// 時間 O(amount × Σ數量)，空間 O(amount × 面額數)（保留每層選擇以回溯）
std::optional<Coins> changeDP(int amount, const Coins& inventory);

int coinCount(const Coins& c);
int coinSum(const Coins& c);

// ---------------------------------------------------------------- 運算式
struct ConvertStep {
    std::string token, action;
    std::vector<std::string> stack, output;
};
struct ConvertResult {
    std::vector<std::string> postfix;
    std::vector<ConvertStep> steps;
};

std::vector<std::string> tokenize(const std::string& expr);
ConvertResult infixToPostfix(const std::string& expr);   // 調度場演算法，記錄每一步
std::vector<std::string> infixToPrefix(const std::string& expr);
double evalPostfix(const std::vector<std::string>& postfix, const std::map<std::string, double>& vars = {});

// ---------------------------------------------------------------- 停車費：前 15 分免費，之後每 30 分 20 元，每 24 小時上限 300 元
int parkingFee(int minutes, bool member = false);

}  // namespace ds
