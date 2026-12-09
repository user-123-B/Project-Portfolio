// containers.hpp — 自行實作的基本資料結構（不使用 STL 容器演算法，只用 std::vector 當底層陣列）
// 張育嘉 B2202803｜資料結構作品
#pragma once
#include <cstddef>
#include <functional>
#include <optional>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace ds {

// ---------------------------------------------------------------- 佇列：環狀陣列，enqueue / dequeue 攤銷 O(1)
template <typename T>
class Queue {
public:
    explicit Queue(std::size_t capacity = 8) : buf_(capacity ? capacity : 1) {}
    bool empty() const { return size_ == 0; }
    std::size_t size() const { return size_; }
    std::size_t capacity() const { return buf_.size(); }

    void enqueue(const T& x) {
        if (size_ == buf_.size()) grow();
        buf_[(head_ + size_) % buf_.size()] = x;
        ++size_;
    }
    T dequeue() {
        if (empty()) throw std::underflow_error("queue underflow");
        T x = std::move(buf_[head_]);
        head_ = (head_ + 1) % buf_.size();
        --size_;
        return x;
    }
    const T& front() const {
        if (empty()) throw std::underflow_error("queue empty");
        return buf_[head_];
    }
    std::vector<T> toVector() const {
        std::vector<T> v;
        for (std::size_t i = 0; i < size_; ++i) v.push_back(buf_[(head_ + i) % buf_.size()]);
        return v;
    }

private:
    void grow() {                                   // 容量加倍並把資料搬回從 0 開始
        std::vector<T> nb(buf_.size() * 2);
        for (std::size_t i = 0; i < size_; ++i) nb[i] = std::move(buf_[(head_ + i) % buf_.size()]);
        buf_.swap(nb);
        head_ = 0;
    }
    std::vector<T> buf_;
    std::size_t head_ = 0, size_ = 0;
};

// ---------------------------------------------------------------- 固定長度環狀紀錄：滿了覆蓋最舊的一筆
template <typename T>
class RingLog {
public:
    explicit RingLog(std::size_t n) : n_(n), q_(n) {}
    void push(const T& x) {
        if (q_.size() == n_) q_.dequeue();
        q_.enqueue(x);
    }
    std::vector<T> toVector() const { return q_.toVector(); }
    std::size_t size() const { return q_.size(); }

private:
    std::size_t n_;
    Queue<T> q_;
};

// ---------------------------------------------------------------- 堆疊
template <typename T>
class Stack {
public:
    void push(const T& x) { a_.push_back(x); }
    T pop() {
        if (a_.empty()) throw std::underflow_error("stack underflow");
        T x = std::move(a_.back());
        a_.pop_back();
        return x;
    }
    const T& top() const {
        if (a_.empty()) throw std::underflow_error("stack empty");
        return a_.back();
    }
    bool empty() const { return a_.empty(); }
    std::size_t size() const { return a_.size(); }
    const std::vector<T>& items() const { return a_; }   // 底 → 頂

private:
    std::vector<T> a_;
};

// ---------------------------------------------------------------- 最小堆積：push / pop O(log n)
template <typename T, typename Cmp = std::less<T>>
class MinHeap {
public:
    explicit MinHeap(Cmp cmp = Cmp()) : cmp_(cmp) {}
    bool empty() const { return h_.empty(); }
    std::size_t size() const { return h_.size(); }
    const T& top() const {
        if (h_.empty()) throw std::underflow_error("heap empty");
        return h_[0];
    }
    void push(const T& x) {
        h_.push_back(x);
        siftUp(h_.size() - 1);
    }
    T pop() {
        if (h_.empty()) throw std::underflow_error("heap empty");
        T top = std::move(h_[0]);
        h_[0] = std::move(h_.back());
        h_.pop_back();
        if (!h_.empty()) siftDown(0);
        return top;
    }
    bool remove(const T& x) {                       // O(n) 搜尋 + O(log n) 調整，給「指定車位」用
        for (std::size_t i = 0; i < h_.size(); ++i)
            if (!cmp_(h_[i], x) && !cmp_(x, h_[i])) {
                h_[i] = std::move(h_.back());
                h_.pop_back();
                if (i < h_.size()) { siftUp(i); siftDown(i); }
                return true;
            }
        return false;
    }
    const std::vector<T>& raw() const { return h_; }

private:
    void siftUp(std::size_t i) {
        while (i > 0) {
            std::size_t p = (i - 1) / 2;
            if (!cmp_(h_[i], h_[p])) break;
            std::swap(h_[i], h_[p]);
            i = p;
        }
    }
    void siftDown(std::size_t i) {
        for (;;) {
            std::size_t l = 2 * i + 1, r = l + 1, m = i;
            if (l < h_.size() && cmp_(h_[l], h_[m])) m = l;
            if (r < h_.size() && cmp_(h_[r], h_[m])) m = r;
            if (m == i) return;
            std::swap(h_[i], h_[m]);
            i = m;
        }
    }
    std::vector<T> h_;
    Cmp cmp_;
};

// ---------------------------------------------------------------- 雜湊表：鏈結法，負載因子 > 0.75 時重新雜湊
inline std::size_t polyHash(const std::string& s) {
    std::size_t h = 0;
    for (unsigned char c : s) h = h * 31u + c;
    return h;
}

template <typename V>
class HashTable {
public:
    explicit HashTable(std::size_t buckets = 11) : b_(buckets) {}

    void set(const std::string& key, const V& val) {
        auto& bk = b_[index(key)];
        for (auto& e : bk)
            if (e.first == key) { e.second = val; return; }
        bk.emplace_back(key, val);
        ++count_;
        if (loadFactor() > 0.75) rehash(b_.size() * 2 + 1);
    }
    std::optional<V> get(const std::string& key) const {
        lastProbes_ = 0;
        for (const auto& e : b_[index(key)]) {
            ++lastProbes_;
            if (e.first == key) return e.second;
        }
        return std::nullopt;
    }
    bool contains(const std::string& key) const { return get(key).has_value(); }
    bool erase(const std::string& key) {
        auto& bk = b_[index(key)];
        for (std::size_t i = 0; i < bk.size(); ++i)
            if (bk[i].first == key) {
                bk.erase(bk.begin() + static_cast<long>(i));
                --count_;
                return true;
            }
        return false;
    }
    std::size_t size() const { return count_; }
    std::size_t bucketCount() const { return b_.size(); }
    double loadFactor() const { return static_cast<double>(count_) / b_.size(); }
    std::size_t lastProbes() const { return lastProbes_; }
    std::size_t longestChain() const {
        std::size_t m = 0;
        for (const auto& bk : b_) m = bk.size() > m ? bk.size() : m;
        return m;
    }
    std::vector<std::pair<std::string, V>> entries() const {
        std::vector<std::pair<std::string, V>> v;
        for (const auto& bk : b_) v.insert(v.end(), bk.begin(), bk.end());
        return v;
    }

private:
    std::size_t index(const std::string& k) const { return polyHash(k) % b_.size(); }
    void rehash(std::size_t m) {
        auto old = entries();
        b_.assign(m, {});
        count_ = 0;
        for (auto& [k, v] : old) set(k, v);
    }
    std::vector<std::vector<std::pair<std::string, V>>> b_;
    std::size_t count_ = 0;
    mutable std::size_t lastProbes_ = 0;
};

}  // namespace ds
