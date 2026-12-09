# DCK 期中專題延伸：堆疊監控儀表板＋Kubernetes 部署

1151 容器技術與 Kubernetes（林祐全 老師）｜資工系 4B 張育嘉 B2202803

期中專題用 Docker Compose 跑 WordPress＋MySQL＋phpMyAdmin（架構見上一層的 `DCK_系統架構圖.drawio`）。
這個資料夾在原專題上加了三件事：

1. **自己寫的服務 `dashboard`**（Python Flask）：連進 MySQL 讀 WordPress 的 `wp_*` 資料表，並對 wordpress、phpmyadmin 做 HTTP 健康檢查，整理成一頁儀表板，每 5 秒更新。
2. **Compose 強化**：加上 healthcheck，`depends_on` 改成等 MySQL 真的可連線（`service_healthy`）才啟動其他服務；密碼移到 `.env`；WordPress 映像檔可直接從 `wordpress.Dockerfile` 建置。
3. **Kubernetes manifests**（`k8s/`）：同一套服務改用 Deployment、Service、PVC、Secret 部署。

![儀表板](images/dashboard.png)

## 服務一覽
| 服務 | 映像檔 | 對外埠（Compose） | NodePort（K8s） |
|---|---|---|---|
| db | mysql:8.0 | 不對外 | 不對外（ClusterIP） |
| wordpress | bobbq/dck-midterm:02803 | 2803 | 30803 |
| phpmyadmin | phpmyadmin:latest | 28031 | 30831 |
| dashboard | bobbq/dck-dashboard:02803 | 28032 | 30832 |

## 執行（Docker Compose）
```powershell
copy .env.example .env          # 第一次執行時
docker compose up -d --build
docker compose ps               # db 顯示 (healthy) 後其他服務才會啟動
```
- WordPress：http://localhost:2803
- phpMyAdmin：http://localhost:28031
- 儀表板：http://localhost:28032　（JSON：`/api/status`，健康檢查：`/healthz`）

推上 Docker Hub：`docker compose push dashboard`

## 執行（Kubernetes，Docker Desktop 內建或 minikube）
```powershell
kubectl apply -k k8s/
kubectl -n dck-02803 get pods,svc,pvc
```
瀏覽器開 http://localhost:30803（WordPress）、http://localhost:30832（儀表板）。移除：`kubectl delete -k k8s/`

| Compose | Kubernetes |
|---|---|
| `services.db` | Deployment `db`（strategy: Recreate）＋ Service `db`＋ PVC `mysql-pvc` |
| named volume `myvolume02803` | PersistentVolumeClaim |
| bind mount `./mywp02803` | PVC `wp-content-pvc` |
| `environment` 密碼 | Secret `db-secret` |
| healthcheck | readinessProbe／livenessProbe |
| `ports: "2803:80"` | Service type NodePort |

dashboard 是無狀態服務，K8s 版開 2 個副本示範水平擴充；MySQL 只能 1 個副本並用 Recreate，避免兩個 Pod 同時寫同一個 PVC。

## 不用 Docker 先看介面
```bash
cd dashboard
pip install -r requirements.txt
set DEMO=1   # macOS／Linux：export DEMO=1
python app.py               # http://localhost:8000，使用範例資料
python ../tests/test_dashboard.py   # 6 項測試
```

## 結構
```
docker-compose.yml       四個服務＋healthcheck＋.env
wordpress.Dockerfile     期中專題的 WordPress 映像檔（寫入 addinfo.txt、UTF-8）
dashboard/               Flask 監控服務（app.py、monitor.py、templates/、Dockerfile）
k8s/                     Namespace、Secret、MySQL、WordPress、phpMyAdmin、dashboard、kustomization
tests/test_dashboard.py  DEMO 模式與服務全掛時的行為
```
