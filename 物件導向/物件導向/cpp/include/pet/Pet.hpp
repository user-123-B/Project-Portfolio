// Pet.hpp — 抽象基底類別 Pet 與三種衍生寵物（繼承、多型、虛擬函式）
// 張育嘉 B2202803｜物件導向作品
#pragma once
#include <iosfwd>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace pet {

// ---------------------------------------------------------------- 值物件
struct Stats {                     // 四項狀態，皆限制在 0–100
    double hunger = 80, happiness = 80, energy = 85, cleanliness = 90;
};

struct Toy {
    std::string name;
    double happy, energy;
    int xp;
};

struct Food {
    std::string name;
    double hunger, happy;
};

enum class Mood { Happy, Normal, Hungry, Tired, Dirty, Sad, Sleeping };
std::string moodName(Mood m);

class Place;                       // 前置宣告（Environment.hpp）
struct Weather;

// 自訂例外：不合理的操作（例如睡覺時餵食）
class PetError : public std::runtime_error {
public:
    using std::runtime_error::runtime_error;
};

// 每種寵物的「個性」：衰減與恢復速度（由衍生類別提供）
struct Traits {
    double hungerDecay, energyDecay, sleepRecover;
};

// ================================================================ 抽象基底類別
class Pet {
public:
    explicit Pet(std::string name);
    virtual ~Pet() = default;

    // ---- 純虛擬函式：每種寵物必須自己實作（多型） ----
    virtual std::string species() const = 0;
    virtual std::vector<Toy> toys() const = 0;
    virtual Traits traits() const = 0;
    virtual std::string speak(Mood m) const = 0;
    virtual std::vector<std::string> art(Mood m) const = 0;   // 主控台 ASCII 圖

    // ---- 可覆寫的虛擬函式：預設行為，衍生類別可修改 ----
    virtual void onPlay(const Toy& t);
    virtual double placePreference(const Place& p) const;     // 不同寵物喜歡不同地點

    // ---- 共同行為（樣板方法：流程固定，細節交給虛擬函式） ----
    void feed(const Food& f);
    void play(std::size_t toyIndex);
    void clean();
    void sleep();
    void tick(const Place& place, const Weather& w);          // 每個模擬週期

    Mood mood() const;
    const Stats& stats() const { return s_; }
    const std::string& name() const { return name_; }
    int level() const { return level_; }
    int xp() const { return xp_; }
    int xpToNext() const { return level_ * 100; }
    bool sleeping() const { return sleeping_; }
    int age() const { return ticks_; }

    // 序列化（存檔／讀檔）
    void save(std::ostream& os) const;
    void load(std::istream& is);

protected:
    Stats s_;
    void addXp(int xp);
    static double clamp(double v);

private:
    std::string name_;
    int level_ = 1, xp_ = 0, ticks_ = 0;
    bool sleeping_ = false;
};

// ================================================================ 衍生類別
class Cat : public Pet {
public:
    using Pet::Pet;
    std::string species() const override { return "Cat"; }
    std::vector<Toy> toys() const override;
    Traits traits() const override { return {1.1, 1.0, 5.5}; }       // 貓：省體力、睡得快
    std::string speak(Mood m) const override;
    std::vector<std::string> art(Mood m) const override;
    double placePreference(const Place& p) const override;           // 貓喜歡臥室、不喜歡公園
};

class Dog : public Pet {
public:
    using Pet::Pet;
    std::string species() const override { return "Dog"; }
    std::vector<Toy> toys() const override;
    Traits traits() const override { return {1.6, 1.5, 4.2}; }       // 狗：吃得多、耗體力
    std::string speak(Mood m) const override;
    std::vector<std::string> art(Mood m) const override;
    void onPlay(const Toy& t) override;                              // 狗玩完會更想出門
    double placePreference(const Place& p) const override;
};

class Rabbit : public Pet {
public:
    using Pet::Pet;
    std::string species() const override { return "Rabbit"; }
    std::vector<Toy> toys() const override;
    Traits traits() const override { return {1.3, 0.8, 5.0}; }
    std::string speak(Mood m) const override;
    std::vector<std::string> art(Mood m) const override;
};

// 工廠函式：依名稱建立寵物（回傳智慧指標，由呼叫端擁有）
std::unique_ptr<Pet> makePet(const std::string& species, const std::string& name);

}  // namespace pet
