// =============================================================
// 演算法課程延伸作品：Boids 魚群 × 圖論演算法 效能實驗
// 作者：張育嘉 B2202803（資工系 4B）
// 環境：Visual Studio 2022（C++17）；亦可用 g++ -O2 -std=c++17 編譯
//
// 對應課程單元（CLRS）
//   Ch03 函數成長      ：比較 O(n^2) 與 O(n·k) 的實測時間
//   Ch05 隨機演算法     ：魚群初始位置以亂數產生（固定種子，可重現）
//   Ch06 Heapsort       ：Dijkstra / Prim 使用二元堆積（priority_queue）
//   Ch08 線性時間排序   ：空間網格以「計數排序」把魚分到格子（O(n + 格數)）
//   Ch20 基本圖演算法   ：BFS 找出魚群的連通子群
//   Ch21 最小生成樹     ：Prim 與 Kruskal（並查集）
//   Ch22 單源最短路徑   ：Dijkstra
//   Ch23 全點對最短路徑 ：Floyd-Warshall，與「每個點跑一次 Dijkstra」比較
// 輸出：bench.csv（給報告畫圖）
// =============================================================
#include <algorithm>
#include <chrono>
#include <climits>
#include <cmath>
#include <cstdio>
#include <functional>
#include <numeric>
#include <queue>
#include <random>
#include <vector>
using namespace std;

struct Fish { float x, y; };
using Clock = chrono::high_resolution_clock;
static double msSince(Clock::time_point t) { return chrono::duration<double, milli>(Clock::now() - t).count(); }

// 魚群：在 W×H 的魚塭內隨機分布（Ch05：亂數產生，固定種子方便重現）
vector<Fish> makeSchool(int n, float W, float H, unsigned seed) {
    mt19937 rng(seed);
    uniform_real_distribution<float> ux(0, W), uy(0, H);
    vector<Fish> f(n);
    for (auto &p : f) p = {ux(rng), uy(rng)};
    return f;
}

// ---------- 方法一：暴力搜尋鄰居 O(n^2) ----------
long long neighborsBrute(const vector<Fish> &f, float R, vector<vector<int>> *adj) {
    long long cnt = 0; int n = f.size(); float R2 = R * R;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++) {
            float dx = f[i].x - f[j].x, dy = f[i].y - f[j].y;
            if (dx * dx + dy * dy < R2) { cnt++; if (adj) { (*adj)[i].push_back(j); (*adj)[j].push_back(i); } }
        }
    return cnt;
}

// ---------- 方法二：空間網格（計數排序分桶）O(n·k) ----------
// 1) 算每條魚所在格子 2) 計數 3) 前綴和 4) 依序放入 —— 即 Ch08 的 Counting Sort
long long neighborsGrid(const vector<Fish> &f, float R, float W, float H, vector<vector<int>> *adj) {
    int n = f.size();
    int gx = max(1, (int)(W / R)), gy = max(1, (int)(H / R));
    vector<int> cell(n), start(gx * gy + 1, 0), order(n);
    for (int i = 0; i < n; i++) {
        int cx = min(gx - 1, (int)(f[i].x / R)), cy = min(gy - 1, (int)(f[i].y / R));
        cell[i] = cy * gx + cx; start[cell[i] + 1]++;
    }
    for (int c = 0; c < gx * gy; c++) start[c + 1] += start[c];          // 前綴和
    vector<int> pos(start.begin(), start.end() - 1);
    for (int i = 0; i < n; i++) order[pos[cell[i]]++] = i;               // 穩定放入
    long long cnt = 0; float R2 = R * R;
    for (int i = 0; i < n; i++) {
        int cx = cell[i] % gx, cy = cell[i] / gx;
        for (int dy = -1; dy <= 1; dy++)
            for (int dx = -1; dx <= 1; dx++) {
                int x = cx + dx, y = cy + dy;
                if (x < 0 || y < 0 || x >= gx || y >= gy) continue;
                int c = y * gx + x;
                for (int k = start[c]; k < start[c + 1]; k++) {
                    int j = order[k];
                    if (j <= i) continue;                                  // 每對只算一次
                    float ddx = f[i].x - f[j].x, ddy = f[i].y - f[j].y;
                    if (ddx * ddx + ddy * ddy < R2) { cnt++; if (adj) { (*adj)[i].push_back(j); (*adj)[j].push_back(i); } }
                }
            }
    }
    return cnt;
}

// ---------- Ch20：BFS 連通分量（魚群裡有幾個子群）----------
int components(const vector<vector<int>> &adj) {
    int n = adj.size(), comp = 0; vector<int> seen(n, 0); queue<int> q;
    for (int s = 0; s < n; s++) {
        if (seen[s]) continue;
        comp++; seen[s] = 1; q.push(s);
        while (!q.empty()) { int u = q.front(); q.pop(); for (int v : adj[u]) if (!seen[v]) { seen[v] = 1; q.push(v); } }
    }
    return comp;
}

// 邊權重 = 兩魚距離（四捨五入成整數，方便與課堂 int 版本一致）
using WGraph = vector<vector<pair<int, int>>>;
WGraph weighted(const vector<Fish> &f, const vector<vector<int>> &adj) {
    WGraph g(f.size());
    for (size_t u = 0; u < adj.size(); u++)
        for (int v : adj[u]) g[u].push_back({v, (int)lround(hypot(f[u].x - f[v].x, f[u].y - f[v].y) * 10)});
    return g;
}

// ---------- Ch21：Prim（二元堆積）----------
long long primMST(const WGraph &g) {
    int V = g.size(); vector<int> key(V, INT_MAX); vector<bool> in(V, false);
    priority_queue<pair<int, int>, vector<pair<int, int>>, greater<pair<int, int>>> pq;
    long long total = 0;
    for (int s = 0; s < V; s++) {                       // 不連通時對每個分量各做一次（最小生成森林）
        if (in[s]) continue;
        key[s] = 0; pq.push({0, s});
        while (!pq.empty()) {
            int u = pq.top().second; pq.pop();
            if (in[u]) continue;
            in[u] = true; total += key[u];
            for (auto &[v, w] : g[u]) if (!in[v] && w < key[v]) { key[v] = w; pq.push({w, v}); }
        }
    }
    return total;
}

// ---------- Ch21：Kruskal（排序 + 並查集）----------
struct Edge { int u, v, w; bool operator<(const Edge &o) const { return w < o.w; } };
long long kruskalMST(const WGraph &g) {
    vector<Edge> E;
    for (size_t u = 0; u < g.size(); u++) for (auto &[v, w] : g[u]) if ((int)u < v) E.push_back({(int)u, v, w});
    sort(E.begin(), E.end());
    vector<int> p(g.size()); iota(p.begin(), p.end(), 0);
    function<int(int)> find = [&](int u) { while (u != p[u]) { p[u] = p[p[u]]; u = p[u]; } return u; };
    long long total = 0;
    for (auto &e : E) { int a = find(e.u), b = find(e.v); if (a != b) { total += e.w; p[b] = a; } }
    return total;
}

// ---------- Ch22：Dijkstra ----------
vector<long long> dijkstra(const WGraph &g, int src) {
    vector<long long> d(g.size(), LLONG_MAX);
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<pair<long long, int>>> pq;
    d[src] = 0; pq.push({0, src});
    while (!pq.empty()) {
        auto [du, u] = pq.top(); pq.pop();
        if (du > d[u]) continue;
        for (auto &[v, w] : g[u]) if (d[v] > du + w) { d[v] = du + w; pq.push({d[v], v}); }
    }
    return d;
}

// ---------- Ch23：Floyd-Warshall ----------
vector<vector<long long>> floyd(const WGraph &g) {
    int V = g.size(); const long long INF = LLONG_MAX / 4;
    vector<vector<long long>> d(V, vector<long long>(V, INF));
    for (int i = 0; i < V; i++) { d[i][i] = 0; for (auto &[v, w] : g[i]) d[i][v] = min<long long>(d[i][v], w); }
    for (int k = 0; k < V; k++) for (int i = 0; i < V; i++) {
        if (d[i][k] >= INF) continue;
        for (int j = 0; j < V; j++) if (d[i][k] + d[k][j] < d[i][j]) d[i][j] = d[i][k] + d[k][j];
    }
    return d;
}

int main() {
    FILE *csv = fopen("bench.csv", "w");
    fprintf(csv, "test,n,a_ms,b_ms,check1,check2,extra\n");
    const float R = 40.f;                 // 鄰居半徑（像素），與網頁版相同
    const double DENS = 1000.0 / (1200.0 * 800.0);   // 固定密度：每 1200×800 有 1000 條魚

    printf("== 1. 鄰居搜尋：暴力 O(n^2) vs 空間網格 O(n·k)（固定密度）==\n");
    for (int n : {250, 500, 1000, 2000, 4000, 8000, 16000}) {
        float scale = (float)sqrt(n / DENS / (1200.0 * 800.0));
        float W = 1200 * scale, H = 800 * scale;
        auto f = makeSchool(n, W, H, 42);
        int rep = n <= 2000 ? 20 : 3;
        auto t = Clock::now(); long long a = 0; for (int r = 0; r < rep; r++) a = neighborsBrute(f, R, nullptr); double ta = msSince(t) / rep;
        t = Clock::now(); long long b = 0; for (int r = 0; r < rep; r++) b = neighborsGrid(f, R, W, H, nullptr); double tb = msSince(t) / rep;
        printf("n=%6d  暴力 %9.3f ms  網格 %7.3f ms  鄰居對數 %lld / %lld %s\n", n, ta, tb, a, b, a == b ? "一致" : "不一致!");
        fprintf(csv, "neighbor,%d,%.4f,%.4f,%lld,%lld,%.2f\n", n, ta, tb, a, b, 2.0 * a / n);
    }

    printf("\n== 2. 最小生成樹：Prim vs Kruskal（魚群鄰近圖）==\n");
    for (int n : {500, 1000, 2000, 4000, 8000, 16000}) {
        float scale = (float)sqrt(n / DENS / (1200.0 * 800.0)); float W = 1200 * scale, H = 800 * scale;
        auto f = makeSchool(n, W, H, 7);
        vector<vector<int>> adj(n); neighborsGrid(f, R * 1.6f, W, H, &adj);
        auto g = weighted(f, adj); long long E = 0; for (auto &a : adj) E += a.size(); E /= 2;
        int comp = components(adj);
        auto t = Clock::now(); long long p = 0; for (int r = 0; r < 5; r++) p = primMST(g); double tp = msSince(t) / 5;
        t = Clock::now(); long long k = 0; for (int r = 0; r < 5; r++) k = kruskalMST(g); double tk = msSince(t) / 5;
        printf("n=%6d E=%7lld 子群=%4d  Prim %7.3f ms  Kruskal %7.3f ms  權重 %lld / %lld %s\n", n, E, comp, tp, tk, p, k, p == k ? "一致" : "不一致!");
        fprintf(csv, "mst,%d,%.4f,%.4f,%lld,%lld,%lld\n", n, tp, tk, p, k, E);
    }

    printf("\n== 3. 全點對最短路徑：V 次 Dijkstra vs Floyd-Warshall ==\n");
    for (int n : {100, 200, 400, 800, 1200}) {
        float scale = (float)sqrt(n / DENS / (1200.0 * 800.0)); float W = 1200 * scale, H = 800 * scale;
        auto f = makeSchool(n, W, H, 11);
        vector<vector<int>> adj(n); neighborsGrid(f, R * 1.8f, W, H, &adj);
        auto g = weighted(f, adj);
        auto t = Clock::now(); long long sumD = 0;
        for (int s = 0; s < n; s++) { auto d = dijkstra(g, s); for (auto x : d) if (x != LLONG_MAX) sumD += x; }
        double td = msSince(t);
        t = Clock::now(); auto F = floyd(g); double tf = msSince(t);
        long long sumF = 0; for (auto &row : F) for (auto x : row) if (x < LLONG_MAX / 4) sumF += x;
        printf("n=%5d  V×Dijkstra %9.3f ms  Floyd %9.3f ms  距離總和 %lld / %lld %s\n", n, td, tf, sumD, sumF, sumD == sumF ? "一致" : "不一致!");
        fprintf(csv, "apsp,%d,%.4f,%.4f,%lld,%lld,0\n", n, td, tf, sumD, sumF);
    }
    fclose(csv);
    puts("\n結果已寫入 bench.csv");
}
