// test_main.cpp — 單元測試（不依賴外部框架）
#include <algorithm>
#include <cmath>
#include <iostream>
#include <random>
#include <string>

#include "ds/algorithms.hpp"
#include "ds/containers.hpp"
#include "ds/systems.hpp"

static int passed = 0, failed = 0;
#define CHECK(cond)                                                                       \
    do {                                                                                  \
        if (cond) ++passed;                                                               \
        else { ++failed; std::cerr << "  FAIL " << __FILE__ << ":" << __LINE__ << "  " #cond "\n"; } \
    } while (0)
#define CHECK_THROWS(expr)                         \
    do {                                           \
        bool t = false;                            \
        try { expr; } catch (...) { t = true; }    \
        CHECK(t);                                  \
    } while (0)

static void testQueue() {
    ds::Queue<int> q(2);
    for (int i = 0; i < 100; ++i) q.enqueue(i);     // 觸發多次擴容
    CHECK(q.size() == 100);
    CHECK(q.capacity() >= 100);
    for (int i = 0; i < 50; ++i) CHECK(q.dequeue() == i);
    for (int i = 100; i < 130; ++i) q.enqueue(i);   // 環狀繞回
    CHECK(q.front() == 50);
    CHECK(q.toVector().back() == 129);
    ds::Queue<int> e;
    CHECK_THROWS(e.dequeue());
    ds::RingLog<int> log(3);
    for (int i = 1; i <= 5; ++i) log.push(i);
    CHECK((log.toVector() == std::vector<int>{3, 4, 5}));
}

static void testStackHeap() {
    ds::Stack<char> s;
    for (char ch : std::string("abc")) s.push(ch);
    CHECK(s.pop() == 'c' && s.top() == 'b');
    std::mt19937 rng(1);
    std::vector<int> v(500);
    for (auto& x : v) x = static_cast<int>(rng() % 1000);
    ds::MinHeap<int> h;
    for (int x : v) h.push(x);
    std::sort(v.begin(), v.end());
    bool sorted = true;
    for (int x : v) sorted &= (h.pop() == x);
    CHECK(sorted);
    CHECK(h.empty());
    ds::MinHeap<int> h2;
    for (int x : {5, 1, 9, 3}) h2.push(x);
    CHECK(h2.remove(1) && h2.top() == 3);
}

static void testHash() {
    ds::HashTable<int> t(3);
    for (int i = 0; i < 1000; ++i) t.set("K" + std::to_string(i), i);
    CHECK(t.size() == 1000);
    CHECK(t.loadFactor() <= 0.75);                  // 自動重新雜湊
    CHECK(*t.get("K777") == 777);
    t.set("K777", -1);
    CHECK(*t.get("K777") == -1 && t.size() == 1000);
    CHECK(t.erase("K1") && !t.contains("K1"));
    CHECK(!t.get("none").has_value());
}

static void testChange() {
    ds::Coins inv{{1, 3}, {5, 1}, {10, 4}, {50, 1}};
    auto d = ds::changeDP(30, inv);
    CHECK(d && ds::coinSum(*d) == 30 && ds::coinCount(*d) == 3);
    ds::Coins trap{{20, 3}, {50, 1}};               // 貪婪法失敗、DP 成功
    CHECK(!ds::changeGreedy(60, trap).has_value());
    auto t = ds::changeDP(60, trap);
    CHECK(t && t->at(20) == 3);
    CHECK(!ds::changeDP(4, ds::Coins{{5, 2}}).has_value());
    // 暴力法驗證 DP 為最少枚數
    std::mt19937 rng(7);
    bool optimal = true;
    for (int trial = 0; trial < 200; ++trial) {
        ds::Coins c{{1, int(rng() % 3)}, {5, int(rng() % 3)}, {10, int(rng() % 3)}, {50, int(rng() % 2)}};
        int amt = static_cast<int>(rng() % 80);
        int best = 1 << 20;
        for (int a = 0; a <= c[1]; ++a) for (int b = 0; b <= c[5]; ++b) for (int e = 0; e <= c[10]; ++e) for (int f = 0; f <= c[50]; ++f)
            if (a + 5 * b + 10 * e + 50 * f == amt) best = std::min(best, a + b + e + f);
        auto r = ds::changeDP(amt, c);
        optimal &= (best == (1 << 20)) ? !r.has_value() : (r && ds::coinCount(*r) == best && ds::coinSum(*r) == amt);
    }
    CHECK(optimal);
}

static void testExpr() {
    auto r = ds::infixToPostfix("a + b * c");
    CHECK((r.postfix == std::vector<std::string>{"a", "b", "c", "*", "+"}));
    CHECK((ds::infixToPostfix("2 ^ 3 ^ 2").postfix == std::vector<std::string>{"2", "3", "2", "^", "^"}));   // 右結合
    CHECK((ds::infixToPrefix("(a + b) * c") == std::vector<std::string>{"*", "+", "a", "b", "c"}));
    CHECK(std::fabs(ds::evalPostfix(ds::infixToPostfix("3 + 4 * 2 / (1 - 5) ^ 2 ^ 3").postfix) - 3.0001220703125) < 1e-12);
    CHECK(ds::evalPostfix(ds::infixToPostfix("x * (y + 1)").postfix, {{"x", 3}, {"y", 4}}) == 15);
    CHECK_THROWS(ds::infixToPostfix("(1 + 2"));
    CHECK_THROWS(ds::evalPostfix(ds::infixToPostfix("1 / 0").postfix));
}

static void testSystems() {
    CHECK(ds::parkingFee(15) == 0);
    CHECK(ds::parkingFee(16) == 20);
    CHECK(ds::parkingFee(95) == 80);
    CHECK(ds::parkingFee(1440 + 31) == 340);
    CHECK(ds::parkingFee(600, true) == 0);
    ds::ParkingLot lot(2);
    CHECK(*lot.enter("A", 0) == 0 && *lot.enter("B", 0) == 1);
    CHECK(!lot.enter("C", 0).has_value() && lot.waiting() == 1);
    auto r = lot.exit("A", 100);
    CHECK(r.found && r.fee == 80 && r.admittedFromQueue == std::string("C"));
    CHECK(lot.spotView()[0] == "C");               // 最近的空位給排隊的車
    CHECK(!lot.exit("Z", 100).found);

    ds::VendingMachine vm({{"水", 20, 1}}, {{10, 0}, {5, 0}, {1, 0}});
    vm.insert(50);
    auto b = vm.select(0);                         // 投 50 買 20，找 30 但機器沒有零錢
    CHECK(!b.ok && vm.state() == ds::VState::Idle);
    vm.insert(10); vm.insert(10);
    CHECK(vm.select(0).ok && vm.products()[0].stock == 0);
    vm.insert(10); vm.insert(10);
    CHECK(!vm.select(0).ok);                       // 售完
    CHECK_THROWS(vm.insert(3));
}

int main() {
    testQueue(); testStackHeap(); testHash(); testChange(); testExpr(); testSystems();
    std::cout << "通過 " << passed << " 項，失敗 " << failed << " 項\n";
    return failed ? 1 : 0;
}
