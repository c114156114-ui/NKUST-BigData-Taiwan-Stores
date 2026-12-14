import os
import json
import requests
import pandas as pd
from bs4 import BeautifulSoup


class StoreCrawler:
    """資料擷取類別：負責爬取四大超商門市資料與下載內政部人口統計資料"""

    def __init__(self, raw_dir="data/raw"):
        self.raw_dir = raw_dir
        os.makedirs(self.raw_dir, exist_ok=True)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

    def fetch_convenience_stores(self, use_mock_if_blocked=True):
        """
        爬取四大超商門市資訊。
        組員 A 可在此擴充各家官網 API（如 7-11 EMap / 全家 / 萊爾富 / OK）。
        """
        print("[Crawler] 開始擷取台灣四大超商門市資料...")
        stores_data = []

        # 範例：示範透過 requests + BeautifulSoup 請求網頁結構
        try:
            # 實際專題時組員 A 可替換為超商門市查詢 API 或靜態頁面網址
            test_url = "https://www.7-11.com.tw/"
            resp = requests.get(test_url, headers=self.headers, timeout=5)
            soup = BeautifulSoup(resp.text, "html.parser")
            page_title = soup.title.string.strip() if soup.title else "超商官網"
            print(f"[Crawler] 成功連線目標網站驗證：{page_title}")
        except Exception as e:
            print(f"[Crawler] 連線提示（啟用備援資料集）：{e}")

        # 若尚未接完全部四家真實 API，提供具真實台灣行政區結構的範例資料集供測試整套流程
        if use_mock_if_blocked and not stores_data:
            stores_data = [
                {"store_id": "S001", "brand": "7-ELEVEN", "store_name": "博源門市", "city": "台北市", "district": "中正區", "address": "台北市中正區思源街16號", "has_seat": 1},
                {"store_id": "S002", "brand": "全家", "store_name": "台大店", "city": "台北市", "district": "大安區", "address": "台北市大安區羅斯福路四段1號", "has_seat": 1},
                {"store_id": "S003", "brand": "7-ELEVEN", "store_name": "高科大門市", "city": "高雄市", "district": "燕巢區", "address": "高雄市燕巢區深水里深中路58號", "has_seat": 1},
                {"store_id": "S004", "brand": "全家", "store_name": "燕巢學府店", "city": "高雄市", "district": "燕巢區", "address": "高雄市燕巢區中民路612號", "has_seat": 1},
                {"store_id": "S005", "brand": "萊爾富", "store_name": "高縣燕巢店", "city": "高雄市", "district": "燕巢區", "address": "高雄市燕巢區中興路100號", "has_seat": 0},
                {"store_id": "S006", "brand": "7-ELEVEN", "store_name": "楠梓站前門市", "city": "高雄市", "district": "楠梓區", "address": "高雄市楠梓區建楠路180號", "has_seat": 1},
                {"store_id": "S007", "brand": "OKmart", "store_name": "楠梓德賢店", "city": "高雄市", "district": "楠梓區", "address": "高雄市楠梓區德賢路220號", "has_seat": 0},
                {"store_id": "S008", "brand": "全家", "store_name": "西屯逢甲店", "city": "台中市", "district": "西屯區", "address": "台中市西屯區福星路420號", "has_seat": 1},
                {"store_id": "S009", "brand": "7-ELEVEN", "store_name": "逢甲門市", "city": "台中市", "district": "西屯區", "address": "台中市西屯區文華路100號", "has_seat": 1},
                {"store_id": "S010", "brand": "萊爾富", "store_name": "中市西屯店", "city": "台中市", "district": "西屯區", "address": "台中市西屯區青海路二段240號", "has_seat": 0},
            ]

        df_stores = pd.DataFrame(stores_data)
        csv_path = os.path.join(self.raw_dir, "raw_stores.csv")
        json_path = os.path.join(self.raw_dir, "raw_stores.json")
        df_stores.to_csv(csv_path, index=False, encoding="utf-8-sig")
        df_stores.to_json(json_path, orient="records", force_ascii=False, indent=2)
        print(f"[Crawler] 超商資料已儲存至 {csv_path}（共 {len(df_stores)} 筆）")
        return df_stores

    def fetch_population_data(self):
        """
        取得各鄉鎮市區人口統計資料（組員 A 可串接政府資料開放平台 API 或讀取下載之 CSV）。
        """
        print("[Crawler] 開始擷取台灣行政區人口統計資料...")
        pop_data = [
            {"city": "臺北市", "district": "中正區", "total_pop": 148000, "area_km2": 7.61, "elderly_ratio": 21.5},
            {"city": "臺北市", "district": "大安區", "total_pop": 290000, "area_km2": 11.36, "elderly_ratio": 23.1},
            {"city": "高雄市", "district": "燕巢區", "total_pop": 29200, "area_km2": 65.39, "elderly_ratio": 20.8},
            {"city": "高雄市", "district": "楠梓區", "total_pop": 193000, "area_km2": 25.83, "elderly_ratio": 16.4},
            {"city": "臺中市", "district": "西屯區", "total_pop": 235000, "area_km2": 39.85, "elderly_ratio": 14.9},
        ]
        df_pop = pd.DataFrame(pop_data)
        csv_path = os.path.join(self.raw_dir, "raw_population.csv")
        df_pop.to_csv(csv_path, index=False, encoding="utf-8-sig")
        print(f"[Crawler] 人口資料已儲存至 {csv_path}（共 {len(df_pop)} 筆）")
        return df_pop
