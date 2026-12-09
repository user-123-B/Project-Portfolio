// Game.hpp — 遊戲控制：管理多隻寵物（組合）、事件通知（觀察者模式）、存檔
#pragma once
#include <functional>
#include <memory>
#include <string>
#include <vector>

#include "pet/Environment.hpp"
#include "pet/Pet.hpp"

namespace pet {

struct Event {
    enum class Type { Info, Action, LevelUp, Warning, Achievement } type;
    std::string message;
};

// 觀察者介面：Game 發生事件時通知所有觀察者
class Observer {
public:
    virtual ~Observer() = default;
    virtual void onEvent(const Event& e) = 0;
};

// 成就系統：同樣是觀察者，只關心特定事件
class AchievementTracker : public Observer {
public:
    void onEvent(const Event& e) override;
    const std::vector<std::string>& unlocked() const { return unlocked_; }

private:
    int actions_ = 0, levelUps_ = 0;
    std::vector<std::string> unlocked_;
};

class Game {
public:
    Game();
    void subscribe(Observer* o) { observers_.push_back(o); }

    Pet& adopt(const std::string& species, const std::string& name);
    void select(std::size_t i);
    Pet& current();
    const std::vector<std::unique_ptr<Pet>>& pets() const { return pets_; }
    std::size_t currentIndex() const { return cur_; }

    void moveTo(const std::string& placeId);
    void setWeather(bool rainy);
    const Place& place() const { return *place_; }
    const Weather& weather() const { return weather_; }

    // 對目前寵物的操作（含例外處理，錯誤轉成 Warning 事件）
    void feed(std::size_t foodIndex);
    void play(std::size_t toyIndex);
    void clean();
    void sleep();
    void tick(int n = 1);                                    // 所有寵物同時經過 n 個週期

    static const std::vector<Food>& foods();
    bool save(const std::string& path) const;
    bool load(const std::string& path);

private:
    void emit(Event::Type t, const std::string& msg);
    template <typename F>
    void act(const std::string& what, F f);

    std::vector<std::unique_ptr<Pet>> pets_;                // Game 擁有寵物（unique_ptr，自動釋放）
    std::size_t cur_ = 0;
    std::unique_ptr<Place> place_;
    Weather weather_;
    std::vector<Observer*> observers_;                      // 不擁有觀察者
};

}  // namespace pet
