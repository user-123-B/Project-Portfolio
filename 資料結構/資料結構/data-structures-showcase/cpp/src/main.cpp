// main.cpp — 資料結構實作展示（主控台互動介面）
// 張育嘉 B2202803｜停車場計費 × 自動販賣機 × 運算式轉換 × 找零 DP × 效能實測
#include <chrono>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <string>

#include "ds/algorithms.hpp"
#include "ds/containers.hpp"
#include "ds/systems.hpp"

#ifdef _WIN32
#include <windows.h>
#endif

namespace c {   // ANSI 顏色
const char* R = "\033[0m";
const char* B = "\033[1m";
const char* DIM = "\033[2m";
const char* RED = "\033[31m";
const char* GRN = "\033[32m";
const char* YEL = "\033[33m";
const char* BLU = "\033[34m";
const char* CYN = "\033[36m";
const char* INV = "\033[7m";
}  // namespace c

// 依顯示寬度補空白（中文字佔 2 格），讓表格在主控台對齊
static int dispWidth(const std::string& s) {
    int w = 0;
    for (std::size_t i = 0; i < s.size();) {
        unsigned char ch = s[i];
        unsigned cp; int len;
        if (ch < 0x80) { cp = ch; len = 1; }
        else if ((ch >> 5) == 6) { cp = ch & 0x1F; len = 2; }
        else if ((ch >> 4) == 14) { cp = ch & 0x0F; len = 3; }
        else { cp = ch & 0x07; len = 4; }
        for (int k = 1; k < len && i + k < s.size(); ++k) cp = (cp << 6) | (s[i + k] & 0x3F);
        w += (cp >= 0x1100 && !(cp >= 0x2500 && cp <= 0x257F)) ? 2 : 1;
        i += len;
    }
    return w;
}
static std::string pad(const std::string& s, int w) { return s + std::string(std::max(0, w - dispWidth(s)), ' '); }
static std::string lpad(const std::string& s, int w) { return std::string(std::max(0, w - dispWidth(s)), ' ') + s; }

static void title(const std::string& t) {
    std::cout << "\n" << c::B << c::CYN << "━━━━ " << t << " " << std::string(40, '-') << c::R << "\n";
}
static std::string coinsStr(const ds::Coins& k) {
    if (k.empty()) return "不需找零";
    std::ostringstream o;
    bool first = true;
    for (auto it = k.rbegin(); it != k.rend(); ++it) {
        o << (first ? "" : "、") << it->first << "×" << it->second;
        first = false;
    }
    return o.str();
}
static std::string hhmm(int m) {
    std::ostringstream o;
    o << std::setw(2) << std::setfill('0') << (m / 60) % 24 << ":" << std::setw(2) << m % 60;
    return o.str();
}

// ================================================================ 1. 停車場
static void drawLot(const ds::ParkingLot& lot) {
    auto v = lot.spotView();
    std::cout << "  入口 → ";
    for (std::size_t i = 0; i < v.size(); ++i) {
        if (v[i].empty()) std::cout << c::GRN << "[" << std::setw(2) << std::setfill('0') << i << "]" << c::R;
        else std::cout << c::RED << c::INV << "[" << std::setw(2) << std::setfill('0') << i << "]" << c::R;
        if (i % 10 == 9 && i + 1 < v.size()) std::cout << "\n         ";
    }
    std::cout << std::setfill(' ') << "\n  " << c::DIM << "綠＝空位  紅＝已停｜空位 " << lot.freeSpots() << "／"
              << lot.capacity() << "，排隊 " << lot.waiting() << " 台" << c::R << "\n";
}

static void parkingDemo(bool interactive) {
    title("停車場計費：雜湊表 × 最小堆積 × 佇列");
    ds::ParkingLot lot(10);
    lot.addMember("MBR-0001");
    int now = 8 * 60;
    auto in = [&](const std::string& p) {
        auto s = lot.enter(p, now);
        if (s) std::cout << "  [" << hhmm(now) << "] " << c::GRN << "入場 " << p << c::R << " → 最小堆積取出最近空位 #" << *s << "\n";
        else std::cout << "  [" << hhmm(now) << "] " << c::YEL << p << " 車位已滿，進入佇列等候" << c::R << "\n";
    };
    auto out = [&](const std::string& p) {
        auto r = lot.exit(p, now);
        if (!r.found) { std::cout << "  " << c::RED << "查無 " << p << "，轉人工處理" << c::R << "\n"; return; }
        std::cout << "  [" << hhmm(now) << "] 離場 " << p << "：雜湊查詢 " << lot.lastProbes() << " 次比對，停 "
                  << r.minutes << " 分，" << c::B << "應付 " << r.fee << " 元" << c::R << "，車位 #" << r.spot << " 放回堆積\n";
        if (r.admittedFromQueue) std::cout << "           " << c::YEL << "佇列中的 " << *r.admittedFromQueue << " 依序入場" << c::R << "\n";
    };
    if (!interactive) {
        const char* plates[] = {"ABC-1234", "MBR-0001", "KLM-5566", "XYZ-7788", "TPE-2026", "TXG-0420",
                                "CCU-0801", "NTU-1111", "NCKU-555", "NTHU-777", "LATE-001", "LATE-002"};
        for (auto p : plates) { in(p); now += 3; }
        drawLot(lot);
        now += 95;  out("ABC-1234");
        now += 60;  out("MBR-0001");
        now += 1500; out("KLM-5566");
        out("NOT-0000");
        drawLot(lot);
        return;
    }
    std::cout << c::DIM << "  指令：in 車牌｜out 車牌｜wait 分鐘｜member 車牌｜show｜q 返回" << c::R << "\n";
    drawLot(lot);
    std::string cmd, arg;
    while (std::cout << c::B << "  停車場> " << c::R && std::cin >> cmd) {
        if (cmd == "q") break;
        if (cmd == "show") { drawLot(lot); continue; }
        std::cin >> arg;
        try {
            if (cmd == "in") in(arg);
            else if (cmd == "out") out(arg);
            else if (cmd == "wait") { now += std::stoi(arg); std::cout << "  現在時間 " << hhmm(now) << "\n"; }
            else if (cmd == "member") { lot.addMember(arg); std::cout << "  已登錄月租車 " << arg << "\n"; }
            else std::cout << "  未知指令\n";
        } catch (const std::exception& e) { std::cout << "  " << c::RED << e.what() << c::R << "\n"; }
    }
}

// ================================================================ 2. 販賣機
static ds::VendingMachine makeMachine() {
    return ds::VendingMachine({{"礦泉水", 20, 5}, {"綠茶", 25, 3}, {"咖啡", 35, 2}, {"運動飲料", 28, 1}},
                              {{1, 3}, {5, 1}, {10, 4}, {50, 1}});
}
static void showMachine(const ds::VendingMachine& vm) {
    std::cout << "  ";
    for (std::size_t i = 0; i < vm.products().size(); ++i) {
        const auto& p = vm.products()[i];
        std::cout << c::B << "(" << i << ")" << c::R << p.name << " $" << p.price
                  << (p.stock ? "" : std::string(c::RED) + "售完" + c::R) << " 剩" << p.stock << "  ";
    }
    std::cout << "\n  " << c::DIM << "零錢庫存：" << coinsStr(vm.coins()) << "｜已投入 " << vm.credit() << " 元" << c::R << "\n";
}
static void buy(ds::VendingMachine& vm, std::size_t i) {
    auto r = vm.select(i);
    std::cout << "  " << (r.ok ? c::GRN : c::RED) << r.message << c::R;
    if (r.ok) {
        std::cout << "（DP 找零：" << coinsStr(r.change) << "，" << ds::coinCount(r.change) << " 枚；貪婪法："
                  << (r.greedyWould ? coinsStr(*r.greedyWould) : std::string(c::YEL) + "找不開！" + c::R) << "）";
    }
    std::cout << "\n";
}
static void vendingDemo(bool interactive) {
    title("自動販賣機：有限狀態機 × 動態規劃找零 × 環狀交易紀錄");
    auto vm = makeMachine();
    showMachine(vm);
    if (!interactive) {
        std::cout << "  投入 50 元，選 (0) 礦泉水 20 元，需找 30 元\n";
        vm.insert(50); buy(vm, 0);
        std::cout << "  投入 50 元，選 (2) 咖啡 35 元，需找 15 元\n";
        vm.insert(50); buy(vm, 2);
        std::cout << "  投入 10 元，選 (1) 綠茶 25 元\n";
        vm.insert(10); buy(vm, 1);
        std::cout << "  按退幣，退回 " << ds::coinSum(vm.cancel()) << " 元\n";
        showMachine(vm);
        std::cout << "  " << c::DIM << "交易紀錄（環狀佇列，保留最近 8 筆）：" << c::R << "\n";
        for (auto& t : vm.history())
            std::cout << "    #" << t.seq << " " << t.product << " 付 " << t.paid << " 找 " << t.change << " ── " << t.result << "\n";
        return;
    }
    std::cout << c::DIM << "  指令：coin 面額｜buy 編號｜cancel｜show｜log｜q 返回" << c::R << "\n";
    std::string cmd;
    while (std::cout << c::B << "  販賣機> " << c::R && std::cin >> cmd) {
        try {
            if (cmd == "q") break;
            else if (cmd == "coin") { int d; std::cin >> d; vm.insert(d); std::cout << "  已投入 " << vm.credit() << " 元\n"; }
            else if (cmd == "buy") { std::size_t i; std::cin >> i; buy(vm, i); }
            else if (cmd == "cancel") std::cout << "  退回 " << coinsStr(vm.cancel()) << "\n";
            else if (cmd == "show") showMachine(vm);
            else if (cmd == "log") for (auto& t : vm.history()) std::cout << "    #" << t.seq << " " << t.product << " " << t.result << "\n";
            else std::cout << "  未知指令\n";
        } catch (const std::exception& e) { std::cout << "  " << c::RED << e.what() << c::R << "\n"; }
    }
}

// ================================================================ 3. 運算式
static std::string join(const std::vector<std::string>& v) {
    std::string s;
    for (auto& x : v) s += (s.empty() ? "" : " ") + x;
    return s;
}
static void exprOnce(const std::string& e) {
    auto r = ds::infixToPostfix(e);
    std::cout << "  中序：" << c::B << e << c::R << "\n";
    std::cout << "  " << pad("讀入", 6) << pad("動作", 30) << pad("堆疊（底→頂）", 16) << "輸出\n";
    for (auto& s : r.steps)
        std::cout << "  " << c::YEL << pad(s.token, 6) << c::R << pad(s.action, 30) << c::CYN << pad(join(s.stack), 16)
                  << c::R << join(s.output) << "\n";
    std::cout << "  後序：" << c::GRN << join(r.postfix) << c::R << "\n  前序：" << c::GRN << join(ds::infixToPrefix(e)) << c::R << "\n";
    try {
        std::cout << "  求值：" << c::B << ds::evalPostfix(r.postfix) << c::R << "\n";
    } catch (const std::exception& ex) {
        std::cout << "  求值：" << c::DIM << ex.what() << c::R << "\n";
    }
}
static void exprDemo(bool interactive) {
    title("運算式轉換：調度場演算法（堆疊）");
    if (!interactive) { exprOnce("3 + 4 * 2 / (1 - 5) ^ 2 ^ 3"); return; }
    std::string line;
    std::getline(std::cin, line);
    while (std::cout << c::B << "  輸入中序運算式（空白返回）> " << c::R && std::getline(std::cin, line) && !line.empty()) {
        try { exprOnce(line); } catch (const std::exception& e) { std::cout << "  " << c::RED << e.what() << c::R << "\n"; }
    }
}

// ================================================================ 4. 找零比較
static void changeDemo() {
    title("找零：貪婪法 vs 有限硬幣動態規劃");
    struct Case { int amount; ds::Coins inv; const char* note; };
    Case cases[] = {
        {30, {{1, 3}, {5, 1}, {10, 4}, {50, 1}}, "一般情況：兩者結果相同"},
        {60, {{1, 0}, {5, 0}, {10, 0}, {20, 3}, {50, 1}}, "50 元先拿走後剩 10 元找不開；DP 改用 20×3"},
        {80, {{1, 0}, {5, 0}, {10, 1}, {20, 4}, {50, 1}}, "貪婪 50＋20＋10 用 3 枚；DP 也找到 3 枚最少解"},
        {4, {{1, 0}, {5, 2}}, "庫存只有 5 元硬幣：兩者都回報無解，機器應退款"},
    };
    for (auto& cs : cases) {
        auto g = ds::changeGreedy(cs.amount, cs.inv), d = ds::changeDP(cs.amount, cs.inv);
        std::cout << "  找 " << std::setw(3) << cs.amount << " 元｜貪婪：" << pad(g ? coinsStr(*g) : "無解", 18)
                  << "｜DP：" << c::GRN << pad(d ? coinsStr(*d) : "無解", 18) << c::R << c::DIM << cs.note << c::R << "\n";
    }
}

// ================================================================ 5. 效能實測
template <typename F>
static double ms(F f) {
    auto t0 = std::chrono::steady_clock::now();
    f();
    return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
}
static void benchDemo(bool csv) {
    title("效能實測：雜湊表 vs 線性搜尋、最小堆積 vs 每次重新排序");
    std::mt19937 rng(2026);
    std::cout << "  " << lpad("n", 8) << lpad("線性搜尋(ms)", 16) << lpad("雜湊表(ms)", 16) << lpad("重新排序(ms)", 16)
              << lpad("堆積(ms)", 14) << "\n";
    if (csv) std::cout << "  CSV:n,linear_ms,hash_ms,resort_ms,heap_ms\n";
    for (int n : {1000, 5000, 20000, 50000}) {
        std::vector<std::string> keys(n);
        for (int i = 0; i < n; ++i) keys[i] = "CAR-" + std::to_string(rng());
        ds::HashTable<int> ht;
        for (int i = 0; i < n; ++i) ht.set(keys[i], i);
        const int Q = 2000;
        volatile long sink = 0;
        double lin = ms([&] {
            for (int q = 0; q < Q; ++q) {
                const auto& k = keys[rng() % n];
                for (int i = 0; i < n; ++i) if (keys[i] == k) { sink += i; break; }
            }
        });
        double hs = ms([&] { for (int q = 0; q < Q; ++q) sink += *ht.get(keys[rng() % n]); });
        // 模擬「每次有車離場就要找最近空位」：重新排序 vs 堆積
        std::vector<int> pool(n);
        for (int i = 0; i < n; ++i) pool[i] = static_cast<int>(rng() % 100000);
        const int OPS = 200;
        double resort = ms([&] {
            auto v = pool;
            for (int o = 0; o < OPS; ++o) { std::sort(v.begin(), v.end()); sink += v[0]; v[0] = static_cast<int>(rng() % 100000); }
        });
        double heap = ms([&] {
            ds::MinHeap<int> h;
            for (int x : pool) h.push(x);
            for (int o = 0; o < OPS; ++o) { sink += h.pop(); h.push(static_cast<int>(rng() % 100000)); }
        });
        std::cout << std::fixed << std::setprecision(2) << "  " << std::setw(8) << n << std::setw(16) << lin << c::GRN << std::setw(16) << hs
                  << c::R << std::setw(16) << resort << c::GRN << std::setw(14) << heap << c::R << "\n";
        if (csv) std::cout << "  CSV:" << n << "," << lin << "," << hs << "," << resort << "," << heap << "\n";
    }
    std::cout << std::defaultfloat << "  " << c::DIM << "查詢 2000 次；堆積欄含建堆時間。雜湊表平均 O(1)，線性搜尋 O(n)；堆積 O(log n)，重新排序 O(n log n)。" << c::R << "\n";
}

// ================================================================ 主選單
int main(int argc, char** argv) {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
    HANDLE h = GetStdHandle(STD_OUTPUT_HANDLE);
    DWORD mode = 0;
    if (GetConsoleMode(h, &mode)) SetConsoleMode(h, mode | 0x0004 /* ENABLE_VIRTUAL_TERMINAL_PROCESSING */);
#endif
    std::string arg = argc > 1 ? argv[1] : "";
    if (arg == "--demo") {
        parkingDemo(false); vendingDemo(false); exprDemo(false); changeDemo(); benchDemo(false);
        return 0;
    }
    if (arg == "--bench") { benchDemo(true); return 0; }

    std::cout << c::B << c::BLU << "\n  ╔══════════════════════════════════════════════╗\n"
              << "  ║   資料結構實作展示（C++17）  張育嘉 B2202803   ║\n"
              << "  ╚══════════════════════════════════════════════╝" << c::R << "\n";
    for (;;) {
        std::cout << "\n  " << c::B << "1" << c::R << " 停車場計費   " << c::B << "2" << c::R << " 自動販賣機   " << c::B << "3" << c::R
                  << " 運算式轉換\n  " << c::B << "4" << c::R << " 找零比較     " << c::B << "5" << c::R << " 效能實測     " << c::B << "6" << c::R
                  << " 自動示範全部   " << c::B << "0" << c::R << " 離開\n  請選擇> ";
        int ch;
        if (!(std::cin >> ch)) return 0;
        switch (ch) {
            case 1: parkingDemo(true); break;
            case 2: vendingDemo(true); break;
            case 3: exprDemo(true); break;
            case 4: changeDemo(); break;
            case 5: benchDemo(false); break;
            case 6: parkingDemo(false); vendingDemo(false); exprDemo(false); changeDemo(); break;
            case 0: return 0;
            default: std::cout << "  請輸入 0～6\n";
        }
    }
}
