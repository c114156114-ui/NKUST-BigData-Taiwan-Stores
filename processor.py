
import os
import sqlite3
import pandas as pd


class DataProcessor:
    """資料清理、整合與統計分析"""

    def __init__(self, processed_dir="data/processed"):
        self.processed_dir = processed_dir
        os.makedirs(self.processed_dir, exist_ok=True)

    def clean_and_merge(self, df_stores, df_pop):

        print("[Processor] 開始執行資料清理與統計分析...")

        df_stores = df_stores.copy()
        df_pop = df_pop.copy()

        # 1. 統一縣市及行政區名稱
        normalize_name = lambda x: (
            str(x).strip()
            .replace("台", "臺")
            .replace("巿", "市")
            if pd.notna(x) else pd.NA
        )

        for df in [df_stores, df_pop]:
            for col in ["city", "district"]:
                df[col] = df[col].apply(normalize_name)
                df[col] = df[col].replace("", pd.NA)

        # 2. 清理超商資料
        df_stores = df_stores.dropna(
            subset=["store_id", "brand"]
        )

        df_stores["store_id"] = (
            df_stores["store_id"].astype(str).str.strip()
        )

        df_stores = df_stores[
            ~df_stores["store_id"].str.lower()
            .isin(["nan", "none", "", "<na>"])
        ]

        df_stores = df_stores.drop_duplicates(
            subset=["brand", "store_id"]
        )

        # 儲存缺少縣市或行政區的門市
        missing_stores = df_stores[
            df_stores[["city", "district"]]
            .isna().any(axis=1)
        ]

        missing_stores.to_csv(
            os.path.join(
                self.processed_dir,
                "missing_district_stores.csv"
            ),
            index=False,
            encoding="utf-8-sig"
        )

        df_stores = df_stores.dropna(
            subset=["city", "district"]
        )

        # 3. 清理人口資料
        numeric_cols = ["total_pop", "area_km2"]

        for col in numeric_cols:
            df_pop[col] = pd.to_numeric(
                df_pop[col].astype(str)
                .str.replace(",", "", regex=False),
                errors="coerce"
            )

        df_pop = df_pop.dropna(
            subset=[
                "city",
                "district",
                "total_pop",
                "area_km2"
            ]
        )

        df_pop = df_pop[
            (df_pop["total_pop"] >= 0) &
            (df_pop["area_km2"] > 0)
        ]

        df_pop = df_pop.drop_duplicates(
            subset=["city", "district"]
        )

        # 4. 計算人口密度
        df_pop["pop_density"] = (
            df_pop["total_pop"] /
            df_pop["area_km2"]
        ).round(2)

        # 5. 檢查無法配對的門市
        matched_stores = df_stores.merge(
            df_pop[["city", "district"]],
            on=["city", "district"],
            how="left",
            indicator=True
        )

        unmatched_stores = matched_stores[
            matched_stores["_merge"] == "left_only"
        ].drop(columns="_merge")

        unmatched_stores.to_csv(
            os.path.join(
                self.processed_dir,
                "unmatched_stores.csv"
            ),
            index=False,
            encoding="utf-8-sig"
        )

        # 6. 統計各行政區超商總數
        store_counts = (
            df_stores.groupby(["city", "district"])
            .agg(store_total=("store_id", "count"))
            .reset_index()
        )

        # 7. 統計四大超商品牌數量
        brand_pivot = pd.pivot_table(
            df_stores,
            index=["city", "district"],
            columns="brand",
            values="store_id",
            aggfunc="count",
            fill_value=0
        ).reset_index()

        brands = [
            "7-ELEVEN",
            "全家",
            "萊爾富",
            "OKmart"
        ]

        for brand in brands:
            if brand not in brand_pivot.columns:
                brand_pivot[brand] = 0

        # 8. 合併人口與超商資料
        df_merged = pd.merge(
            df_pop,
            store_counts,
            on=["city", "district"],
            how="left"
        )

        df_merged = pd.merge(
            df_merged,
            brand_pivot,
            on=["city", "district"],
            how="left"
        )

        count_cols = ["store_total"] + brands

        df_merged[count_cols] = (
            df_merged[count_cols]
            .fillna(0)
            .astype(int)
        )

        # 9. 計算平均每間超商服務人數
        df_merged["people_per_store"] = (
            df_merged["total_pop"] /
            df_merged["store_total"]
            .replace(0, float("nan"))
        ).round(0)

        # 10. 計算每平方公里超商數量
        df_merged["store_density"] = (
            df_merged["store_total"] /
            df_merged["area_km2"]
        ).round(2)

        # 11. 計算每萬人擁有的超商數量
        df_merged["stores_per_10000"] = (
            df_merged["store_total"] /
            df_merged["total_pop"]
            .replace(0, float("nan"))
            * 10000
        ).round(2)

        # 12. 相對供給程度分級
        q1 = df_merged["people_per_store"].quantile(1 / 3)
        q2 = df_merged["people_per_store"].quantile(2 / 3)

        df_merged["competition_level"] = (
            df_merged["people_per_store"].apply(
                lambda p:
                "無門市紀錄" if pd.isna(p)
                else "供給程度相近" if q1 == q2
                else "相對高供給" if p <= q1
                else "相對中供給" if p <= q2
                else "相對低供給"
            )
        )

        # 13. 儲存清理後的超商資料
        df_stores.to_csv(
            os.path.join(
                self.processed_dir,
                "clean_stores.csv"
            ),
            index=False,
            encoding="utf-8-sig"
        )

        # 14. 儲存清理後的人口資料
        df_pop.to_csv(
            os.path.join(
                self.processed_dir,
                "clean_population.csv"
            ),
            index=False,
            encoding="utf-8-sig"
        )

        # 15. 儲存整合後的分析結果
        out_path = os.path.join(
            self.processed_dir,
            "district_analysis.csv"
        )

        df_merged.to_csv(
            out_path,
            index=False,
            encoding="utf-8-sig"
        )

        print("\n[Processor] 資料清理與整合完成！")
        print(f"清理後超商資料：{len(df_stores)} 筆")
        print(f"人口資料：{len(df_pop)} 筆")
        print(f"整合後行政區資料：{len(df_merged)} 筆")
        print(f"缺少行政區資料：{len(missing_stores)} 筆")
        print(f"無法配對的門市：{len(unmatched_stores)} 筆")
        print(f"分析結果已儲存至：{out_path}")

        print("\n[Processor] 行政區分析結果（前10筆）：")

        print(
            df_merged[
                [
                    "city",
                    "district",
                    "total_pop",
                    "store_total",
                    "people_per_store"
                ]
            ].head(10).to_string(index=False)
        )

        return df_stores, df_pop, df_merged


class DatabaseManager:
    """SQLite3 資料庫管理"""

    def __init__(self, db_path="data/taiwan_stores.db"):

        self.db_path = db_path

        os.makedirs(
            os.path.dirname(db_path) or ".",
            exist_ok=True
        )

    def save_to_sqlite(self, df_stores, df_pop, df_merged):

        print("\n[Database] 開始建立 SQLite3 資料庫...")

        with sqlite3.connect(self.db_path) as conn:

            # 建立超商門市資料表
            df_stores.to_sql(
                "stores",
                conn,
                if_exists="replace",
                index=False
            )

            # 建立人口統計資料表
            df_pop.to_sql(
                "population",
                conn,
                if_exists="replace",
                index=False
            )

            # 建立行政區整合分析資料表
            df_merged.to_sql(
                "district_summary",
                conn,
                if_exists="replace",
                index=False
            )

        print("[Database] 三張資料表建立完成！")
        print(f"[Database] 資料庫位置：{self.db_path}")

    def query_city_summary(self):

        """查詢各縣市人口及超商統計"""

        sql = """
        WITH store_counts AS (
            SELECT
                city,
                district,
                COUNT(store_id) AS store_total
            FROM stores
            GROUP BY city, district
        )

        SELECT
            p.city AS 縣市,
            SUM(p.total_pop) AS 總人口數,
            SUM(COALESCE(s.store_total, 0)) AS 超商總數,

            ROUND(
                SUM(p.total_pop) * 1.0 /
                NULLIF(
                    SUM(COALESCE(s.store_total, 0)), 0
                ),
                0
            ) AS 平均每店服務人數

        FROM population p

        LEFT JOIN store_counts s
            ON p.city = s.city
            AND p.district = s.district

        GROUP BY p.city

        ORDER BY 超商總數 DESC;
        """

        with sqlite3.connect(self.db_path) as conn:

            df_sql_result = pd.read_sql_query(
                sql, conn
            )

        print("\n[Database] SQL 查詢結果（各縣市統計）：")
        print(df_sql_result.to_string(index=False))

        return df_sql_result
