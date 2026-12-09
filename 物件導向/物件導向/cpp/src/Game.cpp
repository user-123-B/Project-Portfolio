#include "pet/Game.hpp"

#include <fstream>
#include <sstream>

namespace pet {

Weather sunny() { return {"晴天", 1.0, 0.3}; }
Weather rainy() { return {"雨天", 1.2, -1.1}; }

std::unique_ptr<Place> makePlace(const std::string& id) {
    if (id == "LivingRoom") return std::make_unique<LivingRoom>();
    if (id == "Bedroom") return std::make_unique<Bedroom>();
    if (id == "Park") return std::make_unique<Park>();
    throw PetError("沒有這個地點：" + id);
}

// ---------------------------------------------------------------- 成就（觀察者）
void AchievementTracker::onEvent(const Event& e) {
    auto unlock = [&](const std::string& s) {
        for (auto& u : unlocked_) if (u == s) return;
        unlocked_.push_back(s);
    };
    if (e.type == Event::Type::Action && ++actions_ == 10) unlock("勤勞飼主：完成 10 次照顧");
    if (e.type == Event::Type::LevelUp && ++levelUps_ == 3) unlock("好朋友：親密度升級 3 次");
    if (e.type == Event::Type::Info && e.message.find("領養") != std::string::npos && e.message.find("第 3 隻") != std::string::npos)
        unlock("大家庭：同時照顧 3 隻寵物");
}

// ---------------------------------------------------------------- Game
Game::Game() : place_(std::make_unique<LivingRoom>()), weather_(sunny()) {}

const std::vector<Food>& Game::foods() {
    static const std::vector<Food> f = {{"乾飼料", 25, 2}, {"罐頭", 35, 8}, {"點心", 10, 12}};
    return f;
}

void Game::emit(Event::Type t, const std::string& msg) {
    Event e{t, msg};
    for (auto* o : observers_) o->onEvent(e);
}

Pet& Game::adopt(const std::string& species, const std::string& name) {
    pets_.push_back(makePet(species, name));
    cur_ = pets_.size() - 1;
    emit(Event::Type::Info, "領養了" + pets_.back()->species() + "「" + name + "」（第 " + std::to_string(pets_.size()) + " 隻）");
    return *pets_.back();
}

void Game::select(std::size_t i) {
    if (i >= pets_.size()) throw PetError("沒有這隻寵物");
    cur_ = i;
}

Pet& Game::current() {
    if (pets_.empty()) throw PetError("還沒有領養寵物");
    return *pets_[cur_];
}

void Game::moveTo(const std::string& id) {
    place_ = makePlace(id);
    emit(Event::Type::Info, "移動到" + place_->name());
}
void Game::setWeather(bool r) {
    weather_ = r ? rainy() : sunny();
    emit(Event::Type::Info, "天氣變成" + weather_.name);
}

template <typename F>
void Game::act(const std::string& what, F f) {
    try {
        Pet& p = current();
        int lv = p.level();
        f(p);
        emit(Event::Type::Action, p.name() + " " + what + "｜" + p.speak(p.mood()));
        if (p.level() > lv) emit(Event::Type::LevelUp, "與 " + p.name() + " 的親密度提升到 Lv." + std::to_string(p.level()) + "！");
    } catch (const PetError& e) {
        emit(Event::Type::Warning, e.what());
    }
}

void Game::feed(std::size_t i) {
    if (i >= foods().size()) { emit(Event::Type::Warning, "沒有這種食物"); return; }
    act("吃了" + foods()[i].name, [&](Pet& p) { p.feed(foods()[i]); });
}
void Game::play(std::size_t i) {
    std::string toy = (!pets_.empty() && i < current().toys().size()) ? current().toys()[i].name : "?";
    act("玩" + toy, [&](Pet& p) { p.play(i); });
}
void Game::clean() { act("洗好澡了", [](Pet& p) { p.clean(); }); }
void Game::sleep() { act("去睡覺", [](Pet& p) { p.sleep(); }); }

void Game::tick(int n) {
    for (int k = 0; k < n; ++k)
        for (auto& p : pets_) {
            Mood before = p->mood();
            p->tick(*place_, weather_);                  // 多型：同一個呼叫，貓狗兔各自的衰減速度
            Mood after = p->mood();
            if (after != before && (after == Mood::Hungry || after == Mood::Dirty || after == Mood::Tired || after == Mood::Sad))
                emit(Event::Type::Warning, p->name() + " 現在" + moodName(after) + "：" + p->speak(after));
        }
}

bool Game::save(const std::string& path) const {
    std::ofstream f(path);
    if (!f) return false;
    f << place_->id() << ' ' << (weather_.name == "雨天") << ' ' << cur_ << ' ' << pets_.size() << '\n';
    for (auto& p : pets_) p->save(f);
    return true;
}

bool Game::load(const std::string& path) {
    std::ifstream f(path);
    if (!f) return false;
    std::string placeId;
    bool r;
    std::size_t cur, n;
    f >> placeId >> r >> cur >> n;
    std::vector<std::unique_ptr<Pet>> loaded;
    for (std::size_t i = 0; i < n; ++i) {
        std::string sp, name;
        f >> sp >> name;
        auto p = makePet(sp, name);                     // 工廠依種類建立正確的衍生類別
        p->load(f);
        loaded.push_back(std::move(p));
    }
    if (!f) return false;
    pets_ = std::move(loaded);
    place_ = makePlace(placeId);
    weather_ = r ? rainy() : sunny();
    cur_ = cur < pets_.size() ? cur : 0;
    emit(Event::Type::Info, "讀取存檔：" + std::to_string(n) + " 隻寵物");
    return true;
}

}  // namespace pet
