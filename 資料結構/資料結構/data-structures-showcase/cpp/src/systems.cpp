#include "ds/systems.hpp"

#include <stdexcept>

namespace ds {

// ================================================================ 停車場
ParkingLot::ParkingLot(int spots) : n_(spots), spots_(spots) {
    for (int i = 0; i < spots; ++i) free_.push(i);
}

std::optional<int> ParkingLot::enter(const std::string& plate, int minute) {
    if (parked_.contains(plate)) throw std::invalid_argument("車牌 " + plate + " 已在場內");
    if (free_.empty()) {                              // 車位滿：排入佇列
        waitQ_.enqueue({plate, minute});
        return std::nullopt;
    }
    int spot = free_.pop();                           // A.2 最近的空位 O(log n)
    parked_.set(plate, {plate, spot, minute});        // A.3 寫入雜湊表 平均 O(1)
    spots_[spot] = plate;
    return spot;
}

ParkingLot::ExitResult ParkingLot::exit(const std::string& plate, int minute) {
    ExitResult r;
    auto rec = parked_.get(plate);                    // B.1 雜湊查詢
    if (!rec) return r;                               // 查無此車 → 人工處理
    r.found = true;
    r.spot = rec->spot;
    r.minutes = minute - rec->inMinute;
    r.fee = parkingFee(r.minutes, members_.contains(plate));
    parked_.erase(plate);
    spots_[rec->spot].clear();
    free_.push(rec->spot);                            // B.4 車位放回堆積
    if (!waitQ_.empty()) {                            // 排隊的車依序入場
        auto [p, m] = waitQ_.dequeue();
        enter(p, minute);
        r.admittedFromQueue = p;
    }
    return r;
}

std::vector<std::string> ParkingLot::spotView() const { return spots_; }

// ================================================================ 自動販賣機
VendingMachine::VendingMachine(std::vector<Product> products, Coins coinInventory)
    : products_(std::move(products)), coins_(std::move(coinInventory)) {}

void VendingMachine::insert(int coin) {
    if (coin != 1 && coin != 5 && coin != 10 && coin != 50 && coin != 100)
        throw std::invalid_argument("不接受的面額：" + std::to_string(coin));
    inserted_[coin]++;
    credit_ += coin;
    state_ = VState::HasMoney;
}

Coins VendingMachine::cancel() {
    Coins back = inserted_;
    inserted_.clear();
    credit_ = 0;
    state_ = VState::Idle;
    return back;
}

VendingMachine::BuyResult VendingMachine::select(std::size_t index) {
    BuyResult r;
    auto fail = [&](const std::string& msg) {
        r.message = msg;
        log_.push({++seq_, index < products_.size() ? products_[index].name : "?", credit_, 0, msg});
        return r;
    };
    if (state_ != VState::HasMoney) return fail("請先投幣");
    if (index >= products_.size()) return fail("沒有這個商品");
    Product& p = products_[index];
    if (p.stock <= 0) return fail("已售完");
    if (credit_ < p.price) return fail("金額不足，還差 " + std::to_string(p.price - credit_) + " 元");

    // 投入的錢先放進機器，再用「全部庫存」計算找零（紙鈔不能找零）
    Coins pool = coins_;
    for (auto& [d, k] : inserted_)
        if (d != 100) pool[d] += k;
    int change = credit_ - p.price;
    auto sol = changeDP(change, pool);                // C.2 動態規劃檢查能否找零
    r.greedyWould = changeGreedy(change, pool);
    if (!sol) {
        Coins back = cancel();
        r.message = "零錢不足無法找零，已退還 " + std::to_string(coinSum(back)) + " 元";
        log_.push({++seq_, p.name, coinSum(back), coinSum(back), "找零失敗退款"});
        return r;
    }
    state_ = VState::Dispensing;
    for (auto& [d, k] : sol.value()) pool[d] -= k;
    coins_ = pool;
    p.stock--;
    r.ok = true;
    r.change = *sol;
    r.message = "出貨：" + p.name + (change ? "，找零 " + std::to_string(change) + " 元" : "");
    log_.push({++seq_, p.name, credit_, change, "成功"});     // C.3 寫入環狀交易紀錄
    inserted_.clear();
    credit_ = 0;
    state_ = VState::Idle;                                     // C.4 回到待機
    return r;
}

}  // namespace ds
