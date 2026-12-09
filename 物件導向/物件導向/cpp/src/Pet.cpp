#include "pet/Pet.hpp"

#include <algorithm>
#include <cmath>
#include <istream>
#include <ostream>

#include "pet/Environment.hpp"

namespace pet {

std::string moodName(Mood m) {
    switch (m) {
        case Mood::Happy: return "開心";
        case Mood::Normal: return "普通";
        case Mood::Hungry: return "肚子餓";
        case Mood::Tired: return "很累";
        case Mood::Dirty: return "髒兮兮";
        case Mood::Sad: return "不開心";
        case Mood::Sleeping: return "睡覺中";
    }
    return "";
}

Pet::Pet(std::string name) : name_(std::move(name)) {
    if (name_.empty()) throw PetError("寵物名字不能是空的");
}

double Pet::clamp(double v) { return std::max(0.0, std::min(100.0, std::round(v * 10) / 10)); }

void Pet::addXp(int xp) {
    xp_ += xp;
    while (xp_ >= xpToNext()) { xp_ -= xpToNext(); ++level_; }
}

Mood Pet::mood() const {
    if (sleeping_) return Mood::Sleeping;
    if (s_.hunger < 25) return Mood::Hungry;
    if (s_.energy < 20) return Mood::Tired;
    if (s_.cleanliness < 25) return Mood::Dirty;
    if (s_.happiness < 30) return Mood::Sad;
    if (s_.happiness >= 70 && s_.hunger >= 50) return Mood::Happy;
    return Mood::Normal;
}

void Pet::feed(const Food& f) {
    if (sleeping_) throw PetError(name_ + " 正在睡覺，不能餵食");
    if (s_.hunger >= 95) throw PetError(name_ + " 已經吃很飽了");
    s_.hunger = clamp(s_.hunger + f.hunger);
    s_.happiness = clamp(s_.happiness + f.happy);
    addXp(8);
}

void Pet::play(std::size_t i) {
    if (sleeping_) throw PetError(name_ + " 正在睡覺，不能玩耍");
    auto ts = toys();                                  // 虛擬函式：每種寵物的玩具不同
    if (i >= ts.size()) throw PetError("沒有這個玩具");
    if (s_.energy < 15) throw PetError(name_ + " 太累了，先讓牠休息");
    onPlay(ts[i]);                                     // 虛擬函式：衍生類別可加入特殊反應
}

void Pet::onPlay(const Toy& t) {
    s_.happiness = clamp(s_.happiness + t.happy);
    s_.energy = clamp(s_.energy + t.energy);
    s_.cleanliness = clamp(s_.cleanliness - 4);
    addXp(t.xp);
}

double Pet::placePreference(const Place&) const { return 0.0; }

void Pet::clean() {
    if (sleeping_) throw PetError(name_ + " 正在睡覺，晚點再洗澡");
    s_.cleanliness = 100;
    s_.happiness = clamp(s_.happiness - 3);            // 大部分寵物不愛洗澡
    addXp(5);
}

void Pet::sleep() {
    if (sleeping_) throw PetError(name_ + " 已經在睡了");
    if (s_.energy > 80) throw PetError(name_ + " 還不睏");
    sleeping_ = true;
}

void Pet::tick(const Place& p, const Weather& w) {
    ++ticks_;
    Traits t = traits();
    if (sleeping_) {
        s_.energy = clamp(s_.energy + t.sleepRecover * p.sleepBonus());
        s_.hunger = clamp(s_.hunger - 0.8);
        if (s_.energy >= 100) sleeping_ = false;
        return;
    }
    s_.hunger = clamp(s_.hunger - t.hungerDecay * p.decayMultiplier());
    s_.energy = clamp(s_.energy - t.energyDecay * w.energyDecay);
    s_.cleanliness = clamp(s_.cleanliness - p.dirtRate());
    double happy = -1.1 + placePreference(p) + (p.outdoor() ? w.moodDelta : 0.0);
    if (s_.hunger < 25 || s_.cleanliness < 25) happy -= 1.0;   // 狀態過低時的連動影響
    s_.happiness = clamp(s_.happiness + happy);
}

void Pet::save(std::ostream& os) const {
    os << species() << ' ' << name_ << ' ' << s_.hunger << ' ' << s_.happiness << ' ' << s_.energy << ' ' << s_.cleanliness
       << ' ' << level_ << ' ' << xp_ << ' ' << ticks_ << ' ' << sleeping_ << '\n';
}
void Pet::load(std::istream& is) {
    is >> s_.hunger >> s_.happiness >> s_.energy >> s_.cleanliness >> level_ >> xp_ >> ticks_ >> sleeping_;
}

// ================================================================ 衍生類別
std::vector<Toy> Cat::toys() const { return {{"逗貓棒", 22, -12, 15}, {"毛線球", 18, -8, 12}}; }
std::vector<Toy> Dog::toys() const { return {{"丟飛盤", 26, -18, 22}, {"散步", 20, -14, 25}}; }
std::vector<Toy> Rabbit::toys() const { return {{"紙箱隧道", 20, -10, 14}, {"啃咬木塊", 12, -4, 10}}; }

std::string Cat::speak(Mood m) const {
    switch (m) {
        case Mood::Happy: return "呼嚕呼嚕～";
        case Mood::Hungry: return "喵！（盯著碗）";
        case Mood::Sleeping: return "Zzz…";
        case Mood::Dirty: return "喵…（舔毛舔不完）";
        default: return "喵。";
    }
}
std::string Dog::speak(Mood m) const {
    switch (m) {
        case Mood::Happy: return "汪汪！尾巴搖不停";
        case Mood::Hungry: return "嗚嗚…（叼著碗）";
        case Mood::Sleeping: return "Zzz…（腳在抽動）";
        case Mood::Tired: return "呼…呼…（趴下）";
        default: return "汪！";
    }
}
std::string Rabbit::speak(Mood m) const {
    switch (m) {
        case Mood::Happy: return "（原地跳起來轉圈）";
        case Mood::Hungry: return "（用鼻子推你的手）";
        case Mood::Sleeping: return "（眼睛半開地睡著）";
        default: return "（耳朵動了一下）";
    }
}

std::vector<std::string> Cat::art(Mood m) const {
    std::string eye = m == Mood::Sleeping ? "- -" : m == Mood::Happy ? "^ ^" : "o o";
    return {" /\\_/\\ ", "( " + eye + " )", " > ^ < "};
}
std::vector<std::string> Dog::art(Mood m) const {
    std::string eye = m == Mood::Sleeping ? "-" : m == Mood::Happy ? "^" : "o";
    return {"  / \\__", " (    " + eye + "\\___", " /         O", "/   (_____/", "/_____/   U"};
}
std::vector<std::string> Rabbit::art(Mood m) const {
    std::string eye = m == Mood::Sleeping ? "- -" : m == Mood::Happy ? "^ ^" : "o o";
    return {" (\\(\\ ", " ( " + eye + ")", " o_(\")(\")"};
}

void Dog::onPlay(const Toy& t) {
    Pet::onPlay(t);                                    // 先執行基底類別的共同行為
    s_.hunger = clamp(s_.hunger - 4);                  // 狗玩完會餓
}

double Cat::placePreference(const Place& p) const {
    if (p.id() == "Bedroom") return 0.8;
    if (p.id() == "Park") return -1.2;
    return 0.0;
}
double Dog::placePreference(const Place& p) const { return p.id() == "Park" ? 1.0 : 0.0; }

std::unique_ptr<Pet> makePet(const std::string& sp, const std::string& name) {
    if (sp == "Cat" || sp == "貓") return std::make_unique<Cat>(name);
    if (sp == "Dog" || sp == "狗") return std::make_unique<Dog>(name);
    if (sp == "Rabbit" || sp == "兔") return std::make_unique<Rabbit>(name);
    throw PetError("不支援的寵物種類：" + sp);
}

}  // namespace pet
