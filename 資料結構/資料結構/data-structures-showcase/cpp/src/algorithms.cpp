#include "ds/algorithms.hpp"

#include <cctype>
#include <cmath>
#include <stdexcept>

#include "ds/containers.hpp"

namespace ds {

std::optional<Coins> changeGreedy(int amount, const Coins& inv) {
    Coins out;
    int rest = amount;
    for (auto it = inv.rbegin(); it != inv.rend(); ++it) {      // map 由小到大，反向即由大到小
        int k = std::min(rest / it->first, it->second);
        if (k) { out[it->first] = k; rest -= k * it->first; }
    }
    if (rest != 0) return std::nullopt;
    return out;
}

std::optional<Coins> changeDP(int amount, const Coins& inv) {
    const int INF = 1 << 29;
    std::vector<int> dp(amount + 1, INF);
    dp[0] = 0;
    std::vector<std::pair<int, std::vector<int>>> layers;        // 每種面額保留「用了幾枚」以便回溯
    for (const auto& [d, cnt] : inv) {
        std::vector<int> nd = dp, used(amount + 1, 0);
        for (int c = 1; c <= cnt; ++c)
            for (int v = amount; v >= d * c; --v)
                if (dp[v - d * c] + c < nd[v]) { nd[v] = dp[v - d * c] + c; used[v] = c; }
        layers.emplace_back(d, std::move(used));
        dp.swap(nd);
    }
    if (dp[amount] >= INF) return std::nullopt;
    Coins out;
    int v = amount;
    for (auto it = layers.rbegin(); it != layers.rend(); ++it) {
        int c = it->second[v];
        if (c) { out[it->first] = c; v -= it->first * c; }
    }
    return out;
}

int coinCount(const Coins& c) {
    int s = 0;
    for (auto& [d, k] : c) s += k;
    return s;
}
int coinSum(const Coins& c) {
    int s = 0;
    for (auto& [d, k] : c) s += d * k;
    return s;
}

// ---------------------------------------------------------------- 運算式
static int prec(const std::string& op) {
    if (op == "+" || op == "-") return 1;
    if (op == "*" || op == "/" || op == "%") return 2;
    if (op == "^") return 3;
    return 0;
}
static bool isOperator(const std::string& t) { return prec(t) > 0; }
static bool isOperand(const std::string& t) { return !t.empty() && (std::isalnum(static_cast<unsigned char>(t[0])) || t[0] == '.'); }

std::vector<std::string> tokenize(const std::string& s) {
    std::vector<std::string> t;
    for (std::size_t i = 0; i < s.size();) {
        unsigned char c = s[i];
        if (std::isspace(c)) { ++i; continue; }
        if (std::isdigit(c) || c == '.') {
            std::size_t j = i;
            while (j < s.size() && (std::isdigit(static_cast<unsigned char>(s[j])) || s[j] == '.')) ++j;
            t.push_back(s.substr(i, j - i)); i = j;
        } else if (std::isalpha(c)) {
            std::size_t j = i;
            while (j < s.size() && (std::isalnum(static_cast<unsigned char>(s[j])) || s[j] == '_')) ++j;
            t.push_back(s.substr(i, j - i)); i = j;
        } else if (std::string("+-*/%^()").find(static_cast<char>(c)) != std::string::npos) {
            t.emplace_back(1, static_cast<char>(c)); ++i;
        } else {
            throw std::invalid_argument("無法辨識的字元：" + s.substr(i, 1));
        }
    }
    return t;
}

ConvertResult infixToPostfix(const std::string& expr) {
    ConvertResult r;
    Stack<std::string> st;
    auto log = [&](const std::string& tok, const std::string& act) {
        r.steps.push_back({tok, act, st.items(), r.postfix});
    };
    for (const auto& tk : tokenize(expr)) {
        if (isOperand(tk)) {
            r.postfix.push_back(tk);
            log(tk, "運算元直接輸出");
        } else if (tk == "(") {
            st.push(tk);
            log(tk, "左括號推入堆疊");
        } else if (tk == ")") {
            std::string popped;
            while (!st.empty() && st.top() != "(") { popped += st.top() + " "; r.postfix.push_back(st.pop()); }
            if (st.empty()) throw std::invalid_argument("括號不成對");
            st.pop();
            log(tk, popped.empty() ? "移除左括號" : "彈出 " + popped + "並移除左括號");
        } else {
            std::string popped;
            while (!st.empty() && st.top() != "(" &&
                   (prec(st.top()) > prec(tk) || (prec(st.top()) == prec(tk) && tk != "^"))) {
                popped += st.top() + " ";
                r.postfix.push_back(st.pop());
            }
            st.push(tk);
            log(tk, popped.empty() ? "推入 " + tk : "彈出 " + popped + "再推入 " + tk);
        }
    }
    while (!st.empty()) {
        if (st.top() == "(") throw std::invalid_argument("括號不成對");
        r.postfix.push_back(st.pop());
    }
    log("結束", "清空堆疊");
    return r;
}

std::vector<std::string> infixToPrefix(const std::string& expr) {
    // 反轉 → 交換括號 → 求後序（右結合規則對調）→ 再反轉
    auto tk = tokenize(expr);
    std::vector<std::string> rev(tk.rbegin(), tk.rend()), out;
    Stack<std::string> st;
    for (auto& t : rev) {
        if (t == "(") t = ")";
        else if (t == ")") t = "(";
        if (isOperand(t)) out.push_back(t);
        else if (t == "(") st.push(t);
        else if (t == ")") {
            while (!st.empty() && st.top() != "(") out.push_back(st.pop());
            if (st.empty()) throw std::invalid_argument("括號不成對");
            st.pop();
        } else {
            while (!st.empty() && st.top() != "(" &&
                   (prec(st.top()) > prec(t) || (prec(st.top()) == prec(t) && t == "^")))
                out.push_back(st.pop());
            st.push(t);
        }
    }
    while (!st.empty()) out.push_back(st.pop());
    return {out.rbegin(), out.rend()};
}

double evalPostfix(const std::vector<std::string>& post, const std::map<std::string, double>& vars) {
    Stack<double> st;
    for (const auto& tk : post) {
        if (isOperator(tk)) {
            if (st.size() < 2) throw std::invalid_argument("運算式不完整");
            double b = st.pop(), a = st.pop(), r = 0;
            switch (tk[0]) {
                case '+': r = a + b; break;
                case '-': r = a - b; break;
                case '*': r = a * b; break;
                case '/':
                    if (b == 0) throw std::domain_error("除以零");
                    r = a / b; break;
                case '%': r = std::fmod(a, b); break;
                case '^': r = std::pow(a, b); break;
            }
            st.push(r);
        } else if (std::isdigit(static_cast<unsigned char>(tk[0])) || tk[0] == '.') {
            st.push(std::stod(tk));
        } else {
            auto it = vars.find(tk);
            if (it == vars.end()) throw std::invalid_argument("變數未給值：" + tk);
            st.push(it->second);
        }
    }
    if (st.size() != 1) throw std::invalid_argument("運算式不完整");
    return st.pop();
}

int parkingFee(int minutes, bool member) {
    const int FREE = 15, UNIT = 30, PRICE = 20, CAP = 300;
    if (member || minutes <= FREE) return 0;
    int days = minutes / 1440, rest = minutes - days * 1440;
    int restFee = rest <= 0 ? 0 : std::min((rest + UNIT - 1) / UNIT * PRICE, CAP);
    return days * CAP + restFee;
}

}  // namespace ds
