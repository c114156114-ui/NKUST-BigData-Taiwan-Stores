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
        讀取經濟部商業發展署「全國5大超商資料集」，
        篩選四大超商及核准設立的分公司資料。
        """
        print("[Crawler] 開始讀取四大超商門市資料...")

        input_path = os.path.join(
            self.raw_dir, "全國5大超商資料集.csv"
        )

        df = pd.read_csv(input_path, encoding="utf-8-sig")
        df["分公司地址"] = df["分公司地址"].str.replace("巿", "市", regex=False)

        # 公司名稱對應品牌
        brand_map = {
            "統一超商股份有限公司": "7-ELEVEN",
            "全家便利商店股份有限公司": "全家",
            "萊爾富國際股份有限公司": "萊爾富",
            "富達零售股份有限公司": "OKmart"
        }

        # 只保留四家超商及核准設立的分公司
        df = df[
            df["公司名稱"].isin(brand_map.keys())
            & (df["分公司狀態"] == 1)
        ].copy()

        # 整理必要欄位
        df_stores = pd.DataFrame({
            "store_id": df["分公司統一編號"].astype(str),
            "brand": df["公司名稱"].map(brand_map),
            "store_name": df["分公司名稱"],
            "address": df["分公司地址"],
            "has_seat": None
        })

        
        # 修正地址與門市名稱中的異體字
        df_stores["address"] = df_stores["address"].str.replace(
            "巿", "市", regex=False
        )
        df_stores["store_name"] = df_stores["store_name"].str.replace(
            "巿", "市", regex=False
        )

        # 從地址擷取縣市與行政區
        df_stores["city"] = df_stores["address"].str.extract(
            r"^(.{2,3}[縣市])"
        )[0]

        df_stores["district"] = df_stores["address"].str.extract(
            r"^[^縣市]+[縣市](.{1,4}[區鎮鄉市])"
        )[0]

        # 地址沒有縣市時，嘗試從分公司名稱取得
        missing_city = df_stores["city"].isna()

        df_stores.loc[missing_city, "city"] = (
            df_stores.loc[missing_city, "store_name"]
            .str.extract(r"^(.{2,3}[縣市])")[0]
        )

        # 統一縣市名稱
        df_stores["city"] = df_stores["city"].str.replace(
            "台", "臺", regex=False
        )

        # 保留行政區缺失的資料，不直接刪除


        # 儲存 CSV 與 JSON
        csv_path = os.path.join(self.raw_dir, "raw_stores.csv")
        json_path = os.path.join(self.raw_dir, "raw_stores.json")

        df_stores.to_csv(csv_path, index=False, encoding="utf-8-sig")
        df_stores.to_json(
            json_path, orient="records", force_ascii=False, indent=2
        )

        print(
            f"[Crawler] 超商資料已儲存至 {csv_path}（共 {len(df_stores)} 筆）"
        )

        return df_stores


    
    def fetch_population_data(self):
        """讀取各鄉鎮市區人口統計資料"""
        print("[Crawler] 開始讀取台灣行政區人口統計資料...")

        input_path = os.path.join(
            self.raw_dir, "opendata114N010.csv"
        )

        df = pd.read_csv(
            input_path,
            encoding="utf-8-sig",
            skiprows=1
        )

        # 整理欄位名稱
        df_pop = pd.DataFrame({
            "city": df["區域別"].str.extract(r"^(.{2,3}[縣市])")[0],
            "district": df["區域別"].str.extract(
                r"^[^縣市]+[縣市](.+)$"
            )[0],
            "total_pop": pd.to_numeric(
                df["年底人口數"], errors="coerce"
            ),
            "area_km2": pd.to_numeric(
                df["土地面積"], errors="coerce"
            )
        })

        # 統一縣市名稱
        df_pop["city"] = (
            df_pop["city"]
            .str.replace("台", "臺", regex=False)
        )

        # 排除沒有完整人口資料的地區
        df_pop = df_pop.dropna(
            subset=["city", "district", "total_pop", "area_km2"]
        )

        # 計算人口密度
        df_pop["population_density"] = (
            df_pop["total_pop"] / df_pop["area_km2"]
        )

        csv_path = os.path.join(
            self.raw_dir, "raw_population.csv"
        )

        df_pop.to_csv(
            csv_path, index=False, encoding="utf-8-sig"
        )

        print(
            f"[Crawler] 人口資料已儲存至 {csv_path}（共 {len(df_pop)} 筆）"
        )

        return df_pop

