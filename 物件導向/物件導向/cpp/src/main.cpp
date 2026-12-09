// main.cpp — 虛擬寵物（主控台介面）
// 張育嘉 B2202803｜物件導向作品：抽象類別、繼承、多型、觀察者模式、工廠、智慧指標、例外處理
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>

#include "pet/Game.hpp"

#ifdef _WIN32
#include <windows.h>
#endif

namespace c {
const char* R = "\033[0m"; const char* B = "\033[1m"; const char* DIM = "\033[2m";
const char* RED = "\033[31m"; const char* GRN = "\033[32m"; const char* YEL = "\033[33m";
const char* BLU = "\033[34m"; const char* MAG = "\033[35m"; const char* CYN = "\033[36m";
}  // namespace c

// 觀察者：把事件印到主控台
class ConsoleLogger : public pet::Observer {
public:
    void onEvent(const pet::Event& e) override {
        using T = pet::Event::Type;
        const char* col = e.type == T::Warning ? c::YEL : e.type == T::LevelUp ? c::MAG : e.type == T::Action ? c::GRN : c::CYN;
        const char* tag = e.type == T::Warning ? "注意" : e.type == T::LevelUp ? "升級" : e.type == T::Action ? "動作" : "訊息";
        std::cout << "  " << col << "[" << tag << "] " << e.message << c::R << "\n";
    }
};

static std::string bar(double v) {
    int n = static_cast<int>(v / 5 + 0.5);
    const char* col = v < 25 ? c::RED : v < 50 ? c::YEL : c::GRN;
    std::string s;
    for (int i = 0; i < 20; ++i) s += i < n ? "█" : "░";
    std::ostringstream o;
    o << col << s << c::R << " " << std::setw(5) << std::fixed << std::setprecision(1) << v;
    return o.str();
}

static void render(pet::Game& g) {
    pet::Pet& p = g.current();
    auto art = p.art(p.mood());
    std::vector<std::string> info = {
        std::string(c::B) + p.name() + c::R + "（" + p.species() + "）  親密度 Lv." + std::to_string(p.level()) + "  " +
            std::to_string(p.xp()) + "/" + std::to_string(p.xpToNext()) + " XP",
        "飽食度 " + bar(p.stats().hunger),
        "快樂度 " + bar(p.stats().happiness),
        "體  力 " + bar(p.stats().energy),
        "清潔度 " + bar(p.stats().cleanliness),
        std::string(c::DIM) + "心情：" + pet::moodName(p.mood()) + "｜地點：" + g.place().name() + "｜天氣：" + g.weather().name + c::R,
    };
    std::cout << "\n";
    for (std::size_t i = 0; i < std::max(art.size(), info.size()); ++i) {
        std::string a = i < art.size() ? art[i] : "";
        std::cout << "  " << c::BLU << a << std::string(a.size() < 14 ? 14 - a.size() : 1, ' ') << c::R
                  << (i < info.size() ? info[i] : "") << "\n";
    }
    std::cout << "  " << c::DIM << "「" << p.speak(p.mood()) << "」" << c::R << "\n";
}

static void help() {
    std::cout << c::DIM
              << "  指令：feed 0-2（乾飼料／罐頭／點心）｜play 0-1｜clean｜sleep｜wait 回合｜go LivingRoom/Bedroom/Park\n"
              << "        rain／sun｜adopt Cat/Dog/Rabbit 名字｜pets｜pick 編號｜save｜load｜achieve｜help｜q 離開" << c::R << "\n";
}

static void demo(pet::Game& g, pet::AchievementTracker& ach) {
    g.adopt("Cat", "小橘"); g.adopt("Dog", "旺財"); g.adopt("Rabbit", "棉花");
    g.select(0); render(g);
    std::cout << "\n" << c::B << "── 多型：同樣經過 15 回合，三種寵物的狀態變化不同 ──" << c::R << "\n";
    g.moveTo("Park"); g.setWeather(true); g.tick(15);
    for (std::size_t i = 0; i < g.pets().size(); ++i) {
        auto& p = *g.pets()[i];
        std::cout << "  " << std::left << std::setw(8) << p.species() << std::right << "飽食 " << std::setw(5) << p.stats().hunger
                  << "  體力 " << std::setw(5) << p.stats().energy << "  快樂 " << std::setw(5) << p.stats().happiness
                  << "  → " << p.speak(p.mood()) << "\n";
    }
    std::cout << "\n" << c::B << "── 照顧旺財：食物、玩具（Dog 覆寫 onPlay，玩完會更餓）、例外處理 ──" << c::R << "\n";
    g.select(1);
    g.feed(1); g.play(0); g.play(1); g.clean(); g.feed(0); g.feed(0); g.feed(0); g.feed(1);
    g.sleep();
    g.moveTo("Bedroom"); g.setWeather(false); g.tick(3); g.sleep(); g.feed(0);
    render(g);
    std::cout << "\n" << c::B << "── 存檔與讀檔（工廠依種類重建衍生類別） ──" << c::R << "\n";
    g.save("pet_save.txt");
    pet::Game g2; ConsoleLogger log2; g2.subscribe(&log2);
    g2.load("pet_save.txt"); g2.select(0); render(g2);
    for (int i = 0; i < 6; ++i) { g.select(i % 3); g.feed(2); g.clean(); }
    std::cout << "\n  " << c::MAG << "已解鎖成就：" << c::R;
    for (auto& a : ach.unlocked()) std::cout << "「" << a << "」 ";
    std::cout << "\n";
}

int main(int argc, char** argv) {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8); SetConsoleCP(CP_UTF8);
    HANDLE h = GetStdHandle(STD_OUTPUT_HANDLE); DWORD mode = 0;
    if (GetConsoleMode(h, &mode)) SetConsoleMode(h, mode | 0x0004);
#endif
    pet::Game g;
    ConsoleLogger logger;
    pet::AchievementTracker ach;
    g.subscribe(&logger);
    g.subscribe(&ach);
    if (argc > 1 && std::string(argv[1]) == "--demo") { demo(g, ach); return 0; }

    std::cout << c::B << c::MAG << "\n  ♥ 虛擬寵物（C++17 物件導向）  張育嘉 B2202803 ♥" << c::R << "\n";
    if (g.load("pet_save.txt")) std::cout << "  已讀取上次的存檔\n";
    else {
        std::string sp, name;
        std::cout << "  選擇寵物 Cat／Dog／Rabbit 並取名（例：Cat 小橘）> ";
        while (std::cin >> sp >> name) {
            try { g.adopt(sp, name); break; } catch (const pet::PetError& e) { std::cout << "  " << e.what() << "，請重新輸入> "; }
        }
    }
    help();
    std::string cmd;
    for (;;) {
        render(g);
        std::cout << c::B << "  > " << c::R;
        if (!(std::cin >> cmd) || cmd == "q") break;
        try {
            if (cmd == "feed") { std::size_t i; std::cin >> i; g.feed(i); }
            else if (cmd == "play") { std::size_t i; std::cin >> i; g.play(i); }
            else if (cmd == "clean") g.clean();
            else if (cmd == "sleep") g.sleep();
            else if (cmd == "wait") { int n; std::cin >> n; g.tick(n); }
            else if (cmd == "go") { std::string id; std::cin >> id; g.moveTo(id); }
            else if (cmd == "rain") g.setWeather(true);
            else if (cmd == "sun") g.setWeather(false);
            else if (cmd == "adopt") { std::string sp, n; std::cin >> sp >> n; g.adopt(sp, n); }
            else if (cmd == "pets") for (std::size_t i = 0; i < g.pets().size(); ++i) std::cout << "  " << i << ". " << g.pets()[i]->name() << "（" << g.pets()[i]->species() << "）\n";
            else if (cmd == "pick") { std::size_t i; std::cin >> i; g.select(i); }
            else if (cmd == "save") std::cout << (g.save("pet_save.txt") ? "  已存檔\n" : "  存檔失敗\n");
            else if (cmd == "load") std::cout << (g.load("pet_save.txt") ? "" : "  沒有存檔\n");
            else if (cmd == "achieve") for (auto& a : ach.unlocked()) std::cout << "  ★ " << a << "\n";
            else help();
            g.tick(1);                       // 每個指令後時間前進一回合
        } catch (const pet::PetError& e) {
            std::cout << "  " << c::RED << e.what() << c::R << "\n";
        }
    }
    g.save("pet_save.txt");
    std::cout << "  已自動存檔，下次見！\n";
}
