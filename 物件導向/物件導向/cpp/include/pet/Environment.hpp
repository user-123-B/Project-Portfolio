// Environment.hpp — 地點（抽象類別＋衍生）與天氣
#pragma once
#include <memory>
#include <string>

namespace pet {

struct Weather {
    std::string name;
    double energyDecay;       // 體力消耗倍率
    double moodDelta;         // 每週期快樂度變化（雨天在戶外會下降）
};
Weather sunny();
Weather rainy();

class Place {
public:
    virtual ~Place() = default;
    virtual std::string name() const = 0;
    virtual std::string id() const = 0;
    virtual double decayMultiplier() const { return 1.0; }    // 飽食度衰減倍率
    virtual double dirtRate() const { return 0.8; }           // 清潔度下降速度
    virtual double sleepBonus() const { return 1.0; }         // 睡眠恢復倍率
    virtual bool outdoor() const { return false; }
};

class LivingRoom : public Place {
public:
    std::string name() const override { return "客廳"; }
    std::string id() const override { return "LivingRoom"; }
};
class Bedroom : public Place {
public:
    std::string name() const override { return "臥室"; }
    std::string id() const override { return "Bedroom"; }
    double sleepBonus() const override { return 1.6; }
    double decayMultiplier() const override { return 0.8; }
};
class Park : public Place {
public:
    std::string name() const override { return "公園"; }
    std::string id() const override { return "Park"; }
    double decayMultiplier() const override { return 1.3; }
    double dirtRate() const override { return 1.6; }
    bool outdoor() const override { return true; }
};

std::unique_ptr<Place> makePlace(const std::string& id);

}  // namespace pet
