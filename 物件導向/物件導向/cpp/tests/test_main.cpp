// test_main.cpp — 物件導向設計的單元測試
#include <cstdio>
#include <iostream>
#include <memory>

#include "pet/Game.hpp"

static int passed = 0, failed = 0;
#define CHECK(c) do { if (c) ++passed; else { ++failed; std::cerr << "  FAIL line " << __LINE__ << ": " #c "\n"; } } while (0)
#define CHECK_THROWS(e) do { bool t = false; try { e; } catch (const pet::PetError&) { t = true; } CHECK(t); } while (0)

struct Counter : pet::Observer {
    int warnings = 0, actions = 0, levelups = 0;
    void onEvent(const pet::Event& e) override {
        if (e.type == pet::Event::Type::Warning) ++warnings;
        if (e.type == pet::Event::Type::Action) ++actions;
        if (e.type == pet::Event::Type::LevelUp) ++levelups;
    }
};

int main() {
    // 多型：透過基底類別指標呼叫，得到各自的實作
    std::vector<std::unique_ptr<pet::Pet>> zoo;
    zoo.push_back(pet::makePet("Cat", "A"));
    zoo.push_back(pet::makePet("Dog", "B"));
    zoo.push_back(pet::makePet("Rabbit", "C"));
    CHECK(zoo[0]->species() == "Cat" && zoo[1]->species() == "Dog" && zoo[2]->species() == "Rabbit");
    CHECK(zoo[0]->toys()[0].name == "逗貓棒" && zoo[1]->toys()[0].name == "丟飛盤");
    pet::LivingRoom room;
    pet::Weather w = pet::sunny();
    for (auto& p : zoo) for (int i = 0; i < 10; ++i) p->tick(room, w);
    CHECK(zoo[1]->stats().hunger < zoo[0]->stats().hunger);     // 狗餓得比貓快
    CHECK(zoo[1]->stats().energy < zoo[2]->stats().energy);     // 狗比兔子耗體力

    // 覆寫：Dog::onPlay 會額外扣飽食度
    auto cat = pet::makePet("Cat", "X"), dog = pet::makePet("Dog", "Y");
    double ch = cat->stats().hunger, dh = dog->stats().hunger;
    cat->play(0); dog->play(0);
    CHECK(cat->stats().hunger == ch && dog->stats().hunger == dh - 4);

    // 地點偏好（虛擬函式）：貓在公園不開心，狗在公園開心
    pet::Park park;
    auto c2 = pet::makePet("Cat", "P"), d2 = pet::makePet("Dog", "Q");
    for (int i = 0; i < 10; ++i) { c2->tick(park, w); d2->tick(park, w); }
    CHECK(d2->stats().happiness > c2->stats().happiness);

    // 狀態限制在 0–100，例外處理
    auto r = pet::makePet("Rabbit", "R");
    for (int i = 0; i < 200; ++i) r->tick(park, pet::rainy());
    CHECK(r->stats().hunger == 0 && r->stats().happiness == 0);
    CHECK(r->mood() == pet::Mood::Hungry);
    CHECK_THROWS(r->play(0));                                   // 體力不足
    CHECK_THROWS(pet::makePet("Dragon", "D"));
    CHECK_THROWS(pet::makePet("Cat", ""));
    auto s = pet::makePet("Cat", "S");
    CHECK_THROWS(s->sleep());                                   // 還不睏
    for (int i = 0; i < 30; ++i) s->tick(room, w);
    s->sleep();
    CHECK(s->sleeping() && s->mood() == pet::Mood::Sleeping);
    CHECK_THROWS(s->feed(pet::Game::foods()[0]));
    pet::Bedroom bed;
    for (int i = 0; i < 30 && s->sleeping(); ++i) s->tick(bed, w);
    CHECK(!s->sleeping() && s->stats().energy == 100);         // 睡飽自動醒來

    // 升級
    auto lv = pet::makePet("Dog", "L");
    for (int i = 0; i < 6; ++i) { lv->play(1); for (int k = 0; k < 8; ++k) lv->tick(bed, w); if (lv->stats().energy < 40) { lv->sleep(); while (lv->sleeping()) lv->tick(bed, w); } }
    CHECK(lv->level() >= 2);

    // Game：觀察者、例外轉事件、存檔讀檔
    pet::Game g;
    Counter cnt;
    pet::AchievementTracker ach;
    g.subscribe(&cnt); g.subscribe(&ach);
    g.adopt("Cat", "小橘"); g.adopt("Dog", "旺財"); g.adopt("Rabbit", "棉花");
    CHECK(ach.unlocked().size() == 1);
    g.select(1);
    g.feed(0); g.play(0); g.clean();
    CHECK(cnt.actions == 3);
    g.feed(9);
    g.sleep();                                                  // 玩過後體力 67，可以睡
    g.feed(0);                                                  // 睡覺時餵食 → Warning，不會丟出例外
    CHECK(cnt.warnings == 2 && cnt.actions == 4);
    g.moveTo("Park"); g.tick(5);
    CHECK(g.save("test_save.txt"));
    pet::Game g2;
    CHECK(g2.load("test_save.txt"));
    CHECK(g2.pets().size() == 3 && g2.pets()[1]->species() == "Dog" && g2.pets()[1]->name() == "旺財");
    CHECK(g2.pets()[1]->stats().hunger == g.pets()[1]->stats().hunger);
    CHECK(g2.place().id() == "Park" && g2.currentIndex() == 1);
    std::remove("test_save.txt");

    std::cout << "通過 " << passed << " 項，失敗 " << failed << " 項\n";
    return failed ? 1 : 0;
}
