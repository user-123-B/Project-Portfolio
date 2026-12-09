// systems.hpp — 兩個應用系統：停車場計費、自動販賣機
#pragma once
#include <map>
#include <optional>
#include <string>
#include <vector>

#include "ds/algorithms.hpp"
#include "ds/containers.hpp"

namespace ds {

// ================================================================ 停車場
// 雜湊表：車牌 → 入場紀錄（平均 O(1) 查詢）
// 最小堆積：空車位編號，越小離入口越近（O(log n) 取得最近空位）
// 佇列：車位滿時的入口排隊車輛（FIFO）
struct ParkRecord {
    std::string plate;
    int spot = -1;
    int inMinute = 0;
};

class ParkingLot {
public:
    explicit ParkingLot(int spots);

    // 回傳分配的車位；車位已滿則排入佇列並回傳 nullopt
    std::optional<int> enter(const std::string& plate, int minute);
    struct ExitResult {
        bool found = false;
        int spot = -1, minutes = 0, fee = 0;
        std::optional<std::string> admittedFromQueue;   // 空出車位後，排隊的下一台車
    };
    ExitResult exit(const std::string& plate, int minute);

    void addMember(const std::string& plate) { members_.set(plate, true); }
    int freeSpots() const { return static_cast<int>(free_.size()); }
    int occupied() const { return static_cast<int>(parked_.size()); }
    int waiting() const { return static_cast<int>(waitQ_.size()); }
    int capacity() const { return n_; }
    std::vector<std::string> spotView() const;          // 每格停的車牌（空字串＝空位）
    std::size_t lastProbes() const { return parked_.lastProbes(); }

private:
    int n_;
    HashTable<ParkRecord> parked_;
    HashTable<bool> members_;
    MinHeap<int> free_;
    Queue<std::pair<std::string, int>> waitQ_;
    std::vector<std::string> spots_;
};

// ================================================================ 自動販賣機（有限狀態機）
enum class VState { Idle, HasMoney, Dispensing };

struct Product {
    std::string name;
    int price = 0;
    int stock = 0;
};

struct Transaction {
    int seq = 0;
    std::string product;
    int paid = 0, change = 0;
    std::string result;
};

class VendingMachine {
public:
    VendingMachine(std::vector<Product> products, Coins coinInventory);

    VState state() const { return state_; }
    void insert(int coin);                       // 只接受 1、5、10、50 元硬幣與 100 元紙鈔
    int credit() const { return credit_; }

    struct BuyResult {
        bool ok = false;
        std::string message;
        Coins change;
        std::optional<Coins> greedyWould;        // 若用貪婪法會怎樣（展示 DP 的必要性）
    };
    BuyResult select(std::size_t index);
    Coins cancel();                              // 退幣（退回投入的錢）
    const std::vector<Product>& products() const { return products_; }
    const Coins& coins() const { return coins_; }
    std::vector<Transaction> history() const { return log_.toVector(); }

private:
    std::vector<Product> products_;
    Coins coins_;                                // 機器內各面額硬幣庫存
    Coins inserted_;                             // 本次投入
    int credit_ = 0;
    VState state_ = VState::Idle;
    RingLog<Transaction> log_{8};
    int seq_ = 0;
};

}  // namespace ds
